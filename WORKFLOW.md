# PhoneFarming — Complete Project Workflow

---

## 🏗️ System Architecture Overview




```
┌─────────────────────────────────────────────────────────────────┐
│                        WEB DASHBOARD                            │
│              (Next.js / React / Tailwind CSS)                   │
│     Device Grid │ Task Manager │ Logs │ Live Screen Preview     │
└────────────────────────────┬────────────────────────────────────┘
                             │ REST API + WebSocket
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                     MASTER CONTROLLER                           │
│                    (Python / FastAPI)                            │
│                                                                 │
│   ┌──────────┐  ┌──────────┐  ┌───────────┐  ┌─────────────┐  │
│   │ Device   │  │ Task     │  │ Scheduler │  │ Auth (JWT)  │  │
│   │ API      │  │ CRUD API │  │ API       │  │             │  │
│   └──────────┘  └──────────┘  └───────────┘  └─────────────┘  │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                      TASK QUEUE                                 │
│                  (Redis / RabbitMQ)                              │
│                                                                 │
│   Priority Queue ──► Dead-Letter Queue ──► Retry Queue          │
└────────────────────────────┬────────────────────────────────────┘
                             │
              ┌──────────────┼──────────────┐
              ▼              ▼              ▼
┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐
│  WORKER NODE A   │ │  WORKER NODE B   │ │  WORKER NODE C   │
│  (ThreadPool)    │ │  (ThreadPool)    │ │  (ThreadPool)    │
│                  │ │                  │ │                  │
│  Worker 1→Dev1   │ │  Worker 1→Dev4   │ │  Worker 1→Dev7   │
│  Worker 2→Dev2   │ │  Worker 2→Dev5   │ │  Worker 2→Dev8   │
│  Worker 3→Dev3   │ │  Worker 3→Dev6   │ │  Worker 3→Dev9   │
└────────┬─────────┘ └────────┬─────────┘ └────────┬─────────┘
         │                    │                    │
         ▼                    ▼                    ▼
┌─────────────────────────────────────────────────────────────────┐
│                   DEVICE CONTROL LAYER                          │
│                                                                 │
│  ┌─────────────┐  ┌─────────────────┐  ┌────────────────────┐  │
│  │ ADB Engine  │  │ Screen Recog.   │  │ UI Automation      │  │
│  │ tap/swipe   │  │ OpenCV+Tesseract│  │ Appium/UiAutomator │  │
│  │ text/install│  │ template match  │  │ element find/click │  │
│  └──────┬──────┘  └────────┬────────┘  └─────────┬──────────┘  │
│         └──────────────────┼──────────────────────┘             │
└────────────────────────────┬────────────────────────────────────┘
                             │
              ┌──────────────┼──────────────┐
              ▼              ▼              ▼
         ┌────────┐    ┌────────┐    ┌────────┐
         │📱 Dev1 │    │📱 Dev2 │    │📱 Dev3 │
         │USB/WiFi│    │USB/WiFi│    │USB/WiFi│
         └────────┘    └────────┘    └────────┘
```

---

## 🔄 Task Execution Flow (End-to-End)

```
Step 1: User creates task via Dashboard or API
         │
         ▼
Step 2: Master Controller validates & creates task JSON
         {
           "task_id": "TSK-0001",
           "action": "tap",
           "params": {"x": 540, "y": 1200},
           "target_device": "R5CT1234XYZ",
           "priority": "high"
         }
         │
         ▼
Step 3: Task pushed to Redis Queue (priority-based)
         │
         ▼
Step 4: Worker Node pulls task from queue
         │
         ▼
Step 5: Worker checks device availability
         │
         ├── Device AVAILABLE → Lock device → Step 6
         └── Device BUSY/OFFLINE → Re-queue task → Wait
         │
         ▼
Step 6: Worker executes ADB command on device
         │
         ├── Direct ADB (tap/swipe/text/install)
         ├── Screen Recognition (OpenCV match → tap)
         └── UI Automation (Appium find element → click)
         │
         ▼
Step 7: Capture result (screenshot / logs / status)
         │
         ▼
Step 8: Worker reports result to Master
         │
         ├── SUCCESS → Mark task completed → Release device
         └── FAILURE → Retry (max 3) → Dead-letter queue
         │
         ▼
Step 9: Dashboard updates in real-time via WebSocket
```

---

## 📂 Project Folder Structure

```
PhoneFarming/
│
├── Docs/                          # Architecture documentation
│
├── src/                           # Source code
│   │
│   ├── core/                      # Core modules
│   │   ├── __init__.py
│   │   ├── config.py              # Central configuration
│   │   └── exceptions.py          # Custom exceptions
│   │
│   ├── adb/                       # Phase 0: ADB Control Layer
│   │   ├── __init__.py
│   │   ├── adb_client.py          # ADB command wrapper
│   │   ├── input_controller.py    # tap / swipe / text
│   │   ├── screenshot.py          # screencap / screen grab
│   │   ├── file_manager.py        # push / pull files
│   │   └── app_manager.py         # install / uninstall APKs
│   │
│   ├── device_manager/            # Phase 1: Device Manager
│   │   ├── __init__.py
│   │   ├── discovery.py           # Detect connected devices
│   │   ├── device_info.py         # Metadata (model/version/serial)
│   │   ├── health_check.py        # Battery / status monitoring
│   │   ├── device_state.py        # State: available/busy/offline
│   │   └── auto_reconnect.py      # Auto reconnect logic
│   │
│   ├── vision/                    # Phase 2: Screen Recognition
│   │   ├── __init__.py
│   │   ├── screen_capture.py      # Screenshot → OpenCV array
│   │   ├── preprocessor.py        # Grayscale / resize / threshold
│   │   ├── template_matcher.py    # cv2.matchTemplate
│   │   ├── ocr_reader.py          # Tesseract OCR text detection
│   │   └── coordinate_mapper.py   # Match coords → device coords
│   │
│   ├── automation/                # Phase 3: UI Automation
│   │   ├── __init__.py
│   │   ├── appium_client.py       # Appium session manager
│   │   ├── element_finder.py      # Find elements (id/text/xpath)
│   │   ├── actions.py             # Click / scroll / swipe / type
│   │   └── app_launcher.py        # Open / close apps
│   │
│   ├── queue/                     # Phase 4: Task Queue
│   │   ├── __init__.py
│   │   ├── redis_client.py        # Redis connection
│   │   ├── task_producer.py       # Enqueue tasks
│   │   ├── task_consumer.py       # Dequeue & process tasks
│   │   ├── task_schema.py         # Task JSON schema (Pydantic)
│   │   ├── priority_queue.py      # Priority-based scheduling
│   │   └── dead_letter.py         # Failed task handling
│   │
│   ├── workers/                   # Phase 5: Multi-Device Workers
│   │   ├── __init__.py
│   │   ├── worker_pool.py         # ThreadPoolExecutor setup
│   │   ├── worker.py              # Single device worker
│   │   ├── task_executor.py       # Execute task on device
│   │   ├── heartbeat.py           # Worker health ping
│   │   └── result_reporter.py     # Report results to master
│   │
│   ├── master/                    # Phase 6: Master Controller
│   │   ├── __init__.py
│   │   ├── app.py                 # FastAPI application entry
│   │   ├── routes/
│   │   │   ├── devices.py         # /devices endpoints
│   │   │   ├── tasks.py           # /tasks endpoints
│   │   │   ├── workers.py         # /workers endpoints
│   │   │   └── auth.py            # /auth endpoints
│   │   ├── models/
│   │   │   ├── device_model.py    # Device Pydantic models
│   │   │   ├── task_model.py      # Task Pydantic models
│   │   │   └── user_model.py      # User/Auth models
│   │   ├── websocket_handler.py   # Real-time WebSocket events
│   │   └── scheduler.py           # Task scheduling / cron
│   │
│   ├── network/                   # Phase 7: Network Layer
│   │   ├── __init__.py
│   │   ├── usb_handler.py         # USB ADB connections
│   │   ├── wifi_handler.py        # WiFi ADB (adb connect)
│   │   ├── connection_pool.py     # Connection pool manager
│   │   └── health_monitor.py      # Network health checker
│   │
│   └── monitoring/                # Phase 9: Monitoring
│       ├── __init__.py
│       ├── logger.py              # Central logging
│       ├── device_telemetry.py    # Per-device metrics
│       └── prometheus_exporter.py # Prometheus metrics endpoint
│
├── dashboard/                     # Phase 8: Web Dashboard
│   ├── package.json
│   ├── next.config.js
│   ├── src/
│   │   ├── app/
│   │   │   ├── page.tsx           # Home / Device Grid
│   │   │   ├── tasks/page.tsx     # Task Manager
│   │   │   ├── logs/page.tsx      # Log Viewer
│   │   │   └── settings/page.tsx  # Settings
│   │   ├── components/
│   │   │   ├── DeviceCard.tsx      # Device tile component
│   │   │   ├── TaskTable.tsx       # Task list component
│   │   │   ├── LiveScreen.tsx      # Live screen preview
│   │   │   └── LogStream.tsx       # Real-time log stream
│   │   └── lib/
│   │       ├── api.ts             # API client
│   │       └── websocket.ts       # WebSocket client
│   └── public/
│
├── deploy/                        # Phase 10: Deployment
│   ├── Dockerfile                 # Master container
│   ├── Dockerfile.worker          # Worker container
│   ├── docker-compose.yml         # Local multi-container
│   └── k8s/
│       ├── master-deployment.yaml
│       ├── worker-deployment.yaml
│       ├── redis-deployment.yaml
│       └── hpa.yaml               # Horizontal Pod Autoscaler
│
├── tests/                         # Unit & integration tests
│   ├── test_adb.py
│   ├── test_device_manager.py
│   ├── test_vision.py
│   ├── test_queue.py
│   ├── test_workers.py
│   └── test_api.py
│
├── tasks.csv                      # All project tasks
├── requirements.txt               # Python dependencies
├── .env.example                   # Environment variables template
├── .gitignore
├── LICENSE
└── README.md
```

---

## ⚙️ Phase-by-Phase Development Flow

### Phase 0 — ADB Foundations & Device Control Layer
```
Install ADB SDK
       │
       ▼
Build Python ADB Wrapper (subprocess)
       │
       ├── adb devices → list serials
       ├── adb shell input tap X Y
       ├── adb shell input swipe X1 Y1 X2 Y2
       ├── adb shell input text "hello"
       ├── adb exec-out screencap -p → PNG
       ├── adb push / pull → file transfer
       ├── adb install -r app.apk
       └── adb shell getprop → device info
```

### Phase 1 — Device Manager Module
```
Device Discovery (adb devices)
       │
       ▼
Store Metadata → JSON/CSV
(serial, model, android_version, connection_type)
       │
       ▼
Health Check Loop (every 30s)
       │
       ├── battery level
       ├── screen state (on/off)
       ├── last_seen timestamp
       └── connection alive?
       │
       ▼
State Machine
       │
       ├── AVAILABLE → ready for tasks
       ├── BUSY → task in progress
       ├── OFFLINE → disconnected
       └── ERROR → needs attention
       │
       ▼
Auto-Reconnect (if offline → adb reconnect)
```

### Phase 2 — Screen Recognition Engine
```
Capture Screenshot (adb screencap)
       │
       ▼
Load into OpenCV (cv2.imread → numpy array)
       │
       ▼
Preprocess Image
       │
       ├── convert to grayscale
       ├── resize to standard resolution
       ├── apply blur / threshold
       │
       ▼
┌──────────────────┬──────────────────┐
│  Template Match  │  OCR Detection   │
│  cv2.matchTemp   │  pytesseract     │
│  needle in       │  extract text    │
│  haystack        │  from screen     │
└────────┬─────────┴────────┬─────────┘
         │                  │
         ▼                  ▼
Extract Coordinates    Extract Text
         │                  │
         └────────┬─────────┘
                  ▼
Convert to Device Coordinates
                  │
                  ▼
Execute ADB Tap/Action
```

### Phase 3 — UI Automation Layer
```
Start Appium Server (port 4723)
       │
       ▼
Create Appium Session
       │
       ├── platformName: Android
       ├── deviceName: serial
       ├── appPackage: target app
       └── automationName: UiAutomator2
       │
       ▼
Find UI Element
       │
       ├── by resource-id
       ├── by text content
       ├── by accessibility-id
       └── by xpath
       │
       ▼
Perform Action
       │
       ├── click()
       ├── send_keys("text")
       ├── scroll / swipe
       └── wait_for_element()
       │
       ▼
Verify Result → Screenshot/Assert
       │
       ▼
Close Session
```

### Phase 4 — Task Queue System
```
Master Creates Task
       │
       ▼
Validate Task Schema (Pydantic)
{
  "task_id": "TSK-0001",
  "action": "tap",
  "params": {"x": 540, "y": 1200},
  "priority": 50,
  "max_retries": 3,
  "target_device": "R5CT1234XYZ"
}
       │
       ▼
Push to Redis Priority Queue
       │
       ├── HIGH priority → queue:high
       ├── MEDIUM priority → queue:medium
       └── LOW priority → queue:low
       │
       ▼
Worker Claims Task (BRPOP)
       │
       ▼
Execute Task
       │
       ├── SUCCESS → ACK → Mark completed
       └── FAILURE → Retry count++
                     │
                     ├── retries < max → Re-queue
                     └── retries >= max → Dead-letter queue
```

### Phase 5 — Multi-Device Worker Pool
```
Initialize ThreadPoolExecutor(max_workers=N)
       │
       ▼
Discover All Connected Devices
       │
       ▼
Assign 1 Worker per Device
       │
       ├── Worker-1 → Device-1 (serial: ABC123)
       ├── Worker-2 → Device-2 (serial: DEF456)
       └── Worker-3 → Device-3 (serial: GHI789)
       │
       ▼
Worker Loop:
       │
       ├── 1. Pull task from queue
       ├── 2. Lock assigned device
       ├── 3. Execute ADB/Appium command
       ├── 4. Capture result + screenshot
       ├── 5. Report result to master
       ├── 6. Release device lock
       ├── 7. Send heartbeat ping
       └── 8. Repeat
       │
       ▼
Timeout Handler (if task > 120s → kill & retry)
```

### Phase 6 — Master Controller (FastAPI)
```
FastAPI App (uvicorn)
       │
       ▼
REST API Endpoints:
       │
       ├── GET  /devices           → List all devices
       ├── GET  /devices/{serial}  → Device details
       ├── POST /tasks             → Create new task
       ├── GET  /tasks             → List all tasks
       ├── GET  /tasks/{id}        → Task details & status
       ├── DELETE /tasks/{id}      → Cancel task
       ├── POST /tasks/bulk        → Upload CSV bulk tasks
       ├── GET  /workers           → Worker health status
       ├── POST /auth/login        → JWT login
       └── WS   /ws/events         → Real-time updates
       │
       ▼
Task Scheduler (cron / interval / one-time)
       │
       ▼
Push tasks to Redis Queue
```

### Phase 7 — Network Layer
```
Device Connection Types:
       │
       ├── USB Connection
       │   └── adb -s <serial> shell ...
       │
       ├── WiFi ADB (Android 11+)
       │   ├── adb pair <ip>:<port> <code>
       │   └── adb connect <ip>:<port>
       │
       └── Remote TCP Proxy
           └── VPN / SSH tunnel → remote ADB server
       │
       ▼
Connection Pool Manager
       │
       ├── Track all active connections
       ├── Health ping every 15s
       ├── Auto-reconnect on failure
       └── Max connections per host limit
```

### Phase 8 — Web Dashboard
```
Next.js App
       │
       ▼
Pages:
       │
       ├── / (Home)
       │   └── Device Grid View
       │       ├── Device Card (serial, model, status, thumbnail)
       │       ├── Click → Live Screen Preview (scrcpy stream)
       │       └── Remote Control (tap/swipe from browser)
       │
       ├── /tasks
       │   └── Task Manager
       │       ├── Create Task Form
       │       ├── Task List Table (status, device, result)
       │       ├── Bulk Upload (CSV)
       │       └── Task Templates
       │
       ├── /logs
       │   └── Real-time Log Stream (WebSocket)
       │       ├── Filter by device
       │       ├── Filter by task
       │       └── Search logs
       │
       └── /settings
           ├── Worker Configuration
           ├── Queue Settings
           └── User Management
       │
       ▼
WebSocket Connection → Real-time updates from Master
```

### Phase 9 — Monitoring & Logging
```
Central Logger (Python logging)
       │
       ├── Per-device logs
       ├── Per-task logs
       ├── Per-worker logs
       └── System logs
       │
       ▼
Device Telemetry (every 60s)
       │
       ├── battery_level
       ├── cpu_usage
       ├── memory_usage
       ├── network_status
       └── temperature
       │
       ▼
Prometheus Metrics Endpoint (/metrics)
       │
       ├── device_count{status="available"}
       ├── task_queue_length
       ├── worker_active_count
       ├── task_success_rate
       └── avg_task_duration_seconds
       │
       ▼
Grafana Dashboard
       │
       ├── Device Farm Overview
       ├── Worker Health Charts
       ├── Queue Depth Graph
       └── Alert Rules (disconnect / crash / overflow)
```

### Phase 10 — Scaling & Deployment
```
Docker Build
       │
       ├── Dockerfile (Master + FastAPI)
       ├── Dockerfile.worker (Worker Node)
       └── docker-compose.yml
           ├── master: FastAPI
           ├── redis: Task Queue
           ├── worker-1: Worker Node
           ├── worker-2: Worker Node
           └── grafana: Monitoring
       │
       ▼
Kubernetes Deployment
       │
       ├── Master Deployment (1 replica)
       ├── Worker Deployment (N replicas)
       ├── Redis StatefulSet
       ├── Emulator Pods (Android emulators)
       └── HPA (autoscale workers by queue length)
       │
       ▼
CI/CD (GitHub Actions)
       │
       ├── Build → Test → Docker Build → Push → Deploy
       └── Auto-deploy on main branch merge
```

---

## 🛠️ Tech Stack Summary

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Backend | Python 3.11+ | Core language |
| API | FastAPI + Uvicorn | REST API + WebSocket |
| Queue | Redis | Task queue + caching |
| Device Control | ADB (Android SDK) | Device communication |
| Screen Stream | scrcpy / minicap | Live screen preview |
| Vision | OpenCV + pytesseract | Screen recognition + OCR |
| UI Automation | Appium + UiAutomator2 | Element-based automation |
| Frontend | Next.js + React + Tailwind | Web dashboard |
| Auth | JWT (PyJWT) | API authentication |
| Monitoring | Prometheus + Grafana | Metrics + dashboards |
| Logging | Python logging + structured logs | Central logging |
| Containers | Docker + Docker Compose | Containerization |
| Orchestration | Kubernetes | Production scaling |
| CI/CD | GitHub Actions | Automated pipeline |

---

## 🚀 Quick Start Commands

```bash
# 1. Clone repo
git clone https://github.com/ihimanshunayak/PhoneFarming.git
cd PhoneFarming

# 2. Create virtual environment
python -m venv .venv
.venv\Scripts\activate        # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Setup environment variables
copy .env.example .env

# 5. Start Redis
docker run -d -p 6379:6379 redis:alpine

# 6. Start Master Controller
uvicorn src.master.app:app --reload --port 8000

# 7. Start Worker Node
python -m src.workers.worker_pool

# 8. Start Dashboard
cd dashboard && npm install && npm run dev
```

---

> **Total Tasks: 80** | **Phases: 11** | **See [tasks.csv](tasks.csv) for detailed task breakdown**
