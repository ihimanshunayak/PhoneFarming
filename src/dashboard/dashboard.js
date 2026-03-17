/**
 * PhoneFarming Dashboard JavaScript (T065-T070)
 *
 * Handles: API calls, WebSocket, DOM updates, navigation.
 */

const API_ORIGIN = window.location.protocol === 'file:'
    ? 'http://127.0.0.1:8000'
    : window.location.origin;
const API_BASE = `${API_ORIGIN}/api/v1`;
const WS_PROTOCOL = API_ORIGIN.startsWith('https://') ? 'wss' : 'ws';
const WS_HOST = API_ORIGIN.replace(/^https?:\/\//, '');
const WS_URL = `${WS_PROTOCOL}://${WS_HOST}/ws`;

let ws = null;
let logs = [];

// ── Navigation ────────────────────────────────────────────

document.querySelectorAll('.nav-links li').forEach(li => {
    li.addEventListener('click', () => {
        const page = li.dataset.page;
        switchPage(page);
    });
});

function switchPage(page) {
    document.querySelectorAll('.nav-links li').forEach(li => li.classList.remove('active'));
    document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));

    document.querySelector(`[data-page="${page}"]`).classList.add('active');
    document.getElementById(`page-${page}`).classList.add('active');
    document.getElementById('page-title').textContent = page.charAt(0).toUpperCase() + page.slice(1);

    // Load page data
    if (page === 'dashboard') loadDashboard();
    else if (page === 'devices') loadDevices();
    else if (page === 'tasks') loadTasks();
    else if (page === 'workers') loadWorkers();
}

// ── API Helpers ───────────────────────────────────────────

async function api(method, path, body = null) {
    const opts = {
        method,
        headers: { 'Content-Type': 'application/json' },
    };
    if (body) opts.body = JSON.stringify(body);

    try {
        const resp = await fetch(`${API_BASE}${path}`, opts);
        if (!resp.ok) {
            const err = await resp.json().catch(() => ({}));
            throw new Error(err.detail || `HTTP ${resp.status}`);
        }
        return await resp.json();
    } catch (err) {
        addLog(`API Error: ${method} ${path} — ${err.message}`);
        throw err;
    }
}

// ── Dashboard ─────────────────────────────────────────────

async function loadDashboard() {
    try {
        const [sysInfo, queueStats, workerInfo, deviceInfo] = await Promise.all([
            api('GET', '/system/info'),
            api('GET', '/tasks/stats'),
            api('GET', '/workers/'),
            api('GET', '/devices/'),
        ]);

        document.getElementById('stat-devices').textContent = sysInfo.devices || 0;
        document.getElementById('stat-workers').textContent = sysInfo.workers || 0;
        document.getElementById('stat-queue').textContent = queueStats.queue_size || 0;
        document.getElementById('stat-completed').textContent = workerInfo.total_completed || 0;
        document.getElementById('uptime').textContent = `Uptime: ${formatDuration(sysInfo.uptime)}`;
        renderDashboardDevices(deviceInfo.devices || []);

        // Load recent tasks
        const tasks = await api('GET', '/tasks/?limit=10');
        renderRecentTasks(tasks.tasks || []);

    } catch (err) {
        // Silently handle — might be no server yet
    }
}

function renderRecentTasks(tasks) {
    const el = document.getElementById('recent-tasks');
    if (!tasks.length) {
        el.innerHTML = '<p class="muted">No tasks yet</p>';
        return;
    }
    el.innerHTML = tasks.map(t => `
        <div style="display:flex;justify-content:space-between;padding:6px 0;border-bottom:1px solid var(--border)">
            <span>${t.name || t.task_id}</span>
            <span class="badge badge-${t.status}">${t.status}</span>
        </div>
    `).join('');
}

function renderDashboardDevices(devices) {
    const el = document.getElementById('device-list');
    if (!devices.length) {
        el.innerHTML = '<p class="muted">No devices connected</p>';
        return;
    }

    el.innerHTML = devices.map(d => `
        <div style="display:flex;justify-content:space-between;padding:6px 0;border-bottom:1px solid var(--border)">
            <span><code>${d.serial}</code> ${d.model || ''}</span>
            <span class="badge badge-${d.state === 'device' ? 'online' : 'offline'}">${d.state}</span>
        </div>
    `).join('');
}

// ── Devices ───────────────────────────────────────────────

async function loadDevices() {
    try {
        const data = await api('GET', '/devices/');
        const tbody = document.getElementById('devices-table-body');

        if (!data.devices || !data.devices.length) {
            tbody.innerHTML = '<tr><td colspan="5" class="muted">No devices found</td></tr>';
            return;
        }

        tbody.innerHTML = data.devices.map(d => `
            <tr>
                <td><code>${d.serial}</code></td>
                <td><span class="badge badge-${d.state === 'device' ? 'online' : 'offline'}">${d.state}</span></td>
                <td>${d.model || '—'}</td>
                <td>—</td>
                <td>
                    <button class="btn btn-sm" onclick="checkDeviceHealth('${d.serial}')">Health</button>
                    <button class="btn btn-sm" onclick="takeScreenshot('${d.serial}')">📸</button>
                </td>
            </tr>
        `).join('');
    } catch (err) {
        // handled by api()
    }
}

async function checkDeviceHealth(serial) {
    try {
        const h = await api('GET', `/devices/${serial}/health`);
        alert(`${serial}\n\nOnline: ${h.is_online}\nBattery: ${h.battery_level}%\nScreen: ${h.screen_on ? 'ON' : 'OFF'}\nApp: ${h.current_app || 'N/A'}\nHealthy: ${h.is_healthy}`);
    } catch (err) {
        alert(`Health check failed: ${err.message}`);
    }
}

async function takeScreenshot(serial) {
    try {
        const result = await api('POST', `/devices/${serial}/screenshot`);
        addLog(`Screenshot saved: ${result.screenshot}`);
    } catch (err) {
        addLog(`Screenshot failed: ${err.message}`);
    }
}

function showConnectDialog() {
    document.getElementById('connect-dialog').style.display = 'flex';
}

function hideConnectDialog() {
    document.getElementById('connect-dialog').style.display = 'none';
}

async function connectDevice() {
    const host = document.getElementById('connect-host').value;
    const port = parseInt(document.getElementById('connect-port').value) || 5555;

    try {
        await api('POST', '/devices/connect', { host, port });
        hideConnectDialog();
        loadDevices();
        addLog(`Connected to ${host}:${port}`);
    } catch (err) {
        alert(`Connection failed: ${err.message}`);
    }
}

// ── Tasks ─────────────────────────────────────────────────

async function loadTasks(status = '') {
    try {
        const filter = status ? `?status=${status}` : '';
        const data = await api('GET', `/tasks/${filter}`);
        const tbody = document.getElementById('tasks-table-body');

        if (!data.tasks || !data.tasks.length) {
            tbody.innerHTML = '<tr><td colspan="6" class="muted">No tasks</td></tr>';
            return;
        }

        tbody.innerHTML = data.tasks.map(t => `
            <tr>
                <td><code>${t.task_id}</code></td>
                <td>${t.name || '—'}</td>
                <td><span class="badge badge-${t.status}">${t.status}</span></td>
                <td>${t.assigned_device || '—'}</td>
                <td>${t.duration > 0 ? t.duration.toFixed(1) + 's' : '—'}</td>
                <td>
                    ${t.status === 'pending' || t.status === 'queued' ?
                        `<button class="btn btn-sm btn-danger" onclick="cancelTask('${t.task_id}')">Cancel</button>` : ''
                    }
                    <button class="btn btn-sm" onclick="deleteTask('${t.task_id}')">Delete</button>
                </td>
            </tr>
        `).join('');
    } catch (err) {
        // handled
    }
}

function filterTasks(status) {
    loadTasks(status);
}

function showCreateTaskDialog() {
    document.getElementById('create-task-dialog').style.display = 'flex';
}

function hideCreateTaskDialog() {
    document.getElementById('create-task-dialog').style.display = 'none';
}

async function createTask() {
    const body = {
        name: document.getElementById('task-name').value,
        script_path: document.getElementById('task-script').value,
        package: document.getElementById('task-package').value,
        priority: parseInt(document.getElementById('task-priority').value),
        timeout: parseFloat(document.getElementById('task-timeout').value) || 300,
    };

    try {
        const result = await api('POST', '/tasks/', body);
        hideCreateTaskDialog();
        loadTasks();
        addLog(`Created task: ${result.task_id}`);
    } catch (err) {
        alert(`Failed to create task: ${err.message}`);
    }
}

async function cancelTask(taskId) {
    if (!confirm(`Cancel task ${taskId}?`)) return;
    try {
        await api('POST', `/tasks/${taskId}/cancel`);
        loadTasks();
        addLog(`Cancelled task: ${taskId}`);
    } catch (err) {
        alert(`Cancel failed: ${err.message}`);
    }
}

async function deleteTask(taskId) {
    if (!confirm(`Delete task ${taskId}?`)) return;
    try {
        await api('DELETE', `/tasks/${taskId}`);
        loadTasks();
        addLog(`Deleted task: ${taskId}`);
    } catch (err) {
        alert(`Delete failed: ${err.message}`);
    }
}

// ── Workers ───────────────────────────────────────────────

async function loadWorkers() {
    try {
        const data = await api('GET', '/workers/');
        const statusEl = document.getElementById('worker-pool-status');

        statusEl.innerHTML = `
            <div class="stat">
                <div class="stat-value" style="color:${data.running ? 'var(--success)' : 'var(--danger)'}">${data.running ? '▶' : '⏹'}</div>
                <div class="stat-label">${data.running ? 'Running' : 'Stopped'}</div>
            </div>
            <div class="stat">
                <div class="stat-value">${data.worker_count}</div>
                <div class="stat-label">Workers</div>
            </div>
            <div class="stat">
                <div class="stat-value">${data.idle_workers}</div>
                <div class="stat-label">Idle</div>
            </div>
            <div class="stat">
                <div class="stat-value">${data.busy_workers}</div>
                <div class="stat-label">Busy</div>
            </div>
            <div class="stat">
                <div class="stat-value">${data.total_completed}</div>
                <div class="stat-label">Completed</div>
            </div>
        `;

        const tbody = document.getElementById('workers-table-body');
        const workers = data.workers || {};
        const entries = Object.entries(workers);

        if (!entries.length) {
            tbody.innerHTML = '<tr><td colspan="6" class="muted">No workers</td></tr>';
            return;
        }

        tbody.innerHTML = entries.map(([serial, w]) => `
            <tr>
                <td><code>${w.worker_id}</code></td>
                <td><code>${w.device_serial}</code></td>
                <td><span class="badge badge-${w.state === 'running' ? 'running' : 'idle'}">${w.state}</span></td>
                <td>${w.current_task || '—'}</td>
                <td>${w.stats?.completed || 0}</td>
                <td>${w.stats?.failed || 0}</td>
            </tr>
        `).join('');
    } catch (err) {
        // handled
    }
}

async function startWorkerPool() {
    try {
        await api('POST', '/workers/start');
        loadWorkers();
        addLog('Worker pool started');
    } catch (err) {
        alert(`Start failed: ${err.message}`);
    }
}

async function stopWorkerPool() {
    try {
        await api('POST', '/workers/stop');
        loadWorkers();
        addLog('Worker pool stopped');
    } catch (err) {
        alert(`Stop failed: ${err.message}`);
    }
}

// ── WebSocket ─────────────────────────────────────────────

function connectWebSocket() {
    ws = new WebSocket(WS_URL);

    ws.onopen = () => {
        document.getElementById('ws-status').innerHTML = '<span class="dot connected"></span> Connected';
        ws.send(JSON.stringify({ type: 'subscribe', channel: 'all' }));
        addLog('WebSocket connected');
    };

    ws.onmessage = (event) => {
        try {
            const msg = JSON.parse(event.data);
            if (msg.type === 'event') {
                handleEvent(msg.event, msg.data);
            }
        } catch (err) {
            // ignore parse errors
        }
    };

    ws.onclose = () => {
        document.getElementById('ws-status').innerHTML = '<span class="dot disconnected"></span> Disconnected';
        // Reconnect after 3s
        setTimeout(connectWebSocket, 3000);
    };

    ws.onerror = () => {
        ws.close();
    };
}

function handleEvent(event, data) {
    addLog(`[EVENT] ${event}: ${JSON.stringify(data)}`);

    if (event.startsWith('device.') || event.startsWith('task.') || event.startsWith('worker.')) {
        // Auto-refresh active page
        const activePage = document.querySelector('.nav-links li.active')?.dataset.page;
        if (activePage === 'dashboard') loadDashboard();
        else if (activePage === 'devices') loadDevices();
        else if (activePage === 'tasks') loadTasks();
        else if (activePage === 'workers') loadWorkers();
    }
}

// ── Logs ──────────────────────────────────────────────────

function addLog(message) {
    const timestamp = new Date().toLocaleTimeString();
    logs.push(`[${timestamp}] ${message}`);
    if (logs.length > 500) logs = logs.slice(-500);

    const el = document.getElementById('log-output');
    el.textContent = logs.join('\n');

    if (document.getElementById('auto-scroll')?.checked) {
        el.scrollTop = el.scrollHeight;
    }
}

function clearLogs() {
    logs = [];
    document.getElementById('log-output').textContent = '';
}

// ── Utilities ─────────────────────────────────────────────

function formatDuration(seconds) {
    if (!seconds || seconds < 0) return '--';
    const h = Math.floor(seconds / 3600);
    const m = Math.floor((seconds % 3600) / 60);
    const s = Math.floor(seconds % 60);
    if (h > 0) return `${h}h ${m}m`;
    if (m > 0) return `${m}m ${s}s`;
    return `${s}s`;
}

async function refreshAll() {
    const activePage = document.querySelector('.nav-links li.active')?.dataset.page;
    if (activePage === 'dashboard') loadDashboard();
    else if (activePage === 'devices') loadDevices();
    else if (activePage === 'tasks') loadTasks();
    else if (activePage === 'workers') loadWorkers();
    addLog('Refreshed');
}

// ── Init ──────────────────────────────────────────────────

document.addEventListener('DOMContentLoaded', () => {
    loadDashboard();
    connectWebSocket();

    // Auto-refresh every 10s
    setInterval(() => {
        const activePage = document.querySelector('.nav-links li.active')?.dataset.page;
        if (activePage === 'dashboard') loadDashboard();
        else if (activePage === 'devices') loadDevices();
        else if (activePage === 'tasks') loadTasks(document.getElementById('task-filter')?.value || '');
        else if (activePage === 'workers') loadWorkers();
    }, 10000);
});
