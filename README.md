<<<<<<< Updated upstream
# PhoneFarming#


=================================================

# PhoneFarming

**Scalable Android Device Farm Automation** — control multiple Android devices from a single master API, execute automated tasks in parallel, and monitor everything through Grafana dashboards.

-----
## Features

| Area | Capabilities |
|------|-------------|
| **ADB Layer** | Device discovery, tap/swipe/text input, screenshots, file push/pull, APK management |
| **Screen Recognition** | Template matching (OpenCV), OCR (Tesseract), multi-template & confidence thresholds |
| **UI Automation** | Appium integration, element finding, gestures, explicit waits, human-like behavior |
| **Task Queue** | Priority queue, retry logic, dead-letter queue, task lifecycle tracking |
| **Multi-Device Workers** | Thread-pool workers, device-per-worker, heartbeats, timeouts, concurrent ADB limiter |
| **REST API** | FastAPI endpoints for devices, tasks, workers, system info, WebSocket events |
| **Web Dashboard** | Device grid, live screen preview, task management, log viewer, remote control |
| **Auth & Security** | JWT tokens, API keys, rate limiting, security headers |
| **Monitoring** | Prometheus metrics, Grafana dashboards, alert rules (queue/failure/device) |
| **Deployment** | Docker, Docker Compose, Kubernetes (HPA, network policies), CI/CD via GitHub Actions |

---

## Architecture
## Architecture
## Architecture

```
┌─────────────────────────────────────────────────────┐
│                   Web Dashboard                      │
│            (HTML/JS — device grid, tasks)            │
└────────────────────┬────────────────────────────────┘
                     │ HTTP / WebSocket
┌────────────────────▼────────────────────────────────┐
│              Master Controller (FastAPI)             │
│  /api/v1/devices  /api/v1/tasks  /api/v1/workers    │
│  /metrics         /ws            /health             │
└───┬──────────┬──────────┬───────────────────────────┘
    │          │          │
    ▼          ▼          ▼
┌────────┐ ┌────────┐ ┌───────────────┐
│ Device │ │  Task  │ │ Worker Pool   │
│ Manager│ │ Queue  │ │ (ThreadPool)  │
└───┬────┘ └───┬────┘ └──────┬────────┘
    │          │              │
    ▼          ▼              ▼
┌─────────────────────────────────────────────────────┐
│              ADB Layer + Appium + Vision             │
│      (adb_client, input_controller, template_matcher)│
└─────────────────────┬───────────────────────────────┘
                      │ USB / TCP (WiFi ADB)
              ┌───────▼───────┐
              │ Android Devices│
              └───────────────┘
```

---

## Quick Start (Docker Compose)

```bash
# Clone
git clone https://github.com/ihimanshunayak/PhoneFarming.git
cd PhoneFarming

# Configure
cp .env.example .env
# Edit .env with your settings

# Launch (master + Prometheus + Grafana + Alertmanager)
docker compose up -d

# Open dashboard
# App:        http://localhost:8000
# Grafana:    http://localhost:3000  (admin / phonefarming)
# Prometheus: http://localhost:9090
```

---

## Development Setup

```bash
# Python 3.11+
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Linux/macOS

pip install -r requirements.txt

# Run the master controller
python main.py --reload

# Run tests
python -m pytest tests/ -v
```

### Prerequisites

- **ADB** — Android SDK Platform Tools in PATH
- **Tesseract OCR** — for text recognition (`pytesseract`)
- **Appium** — (optional) for advanced UI automation

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/devices/` | List connected devices |
| `GET` | `/api/v1/devices/{serial}` | Device info |
| `GET` | `/api/v1/devices/{serial}/health` | Device health check |
| `POST` | `/api/v1/devices/connect` | Connect TCP/WiFi device |
| `POST` | `/api/v1/tasks/` | Create a task |
| `POST` | `/api/v1/tasks/batch` | Batch create tasks |
| `GET` | `/api/v1/tasks/` | List tasks (filter by status) |
| `GET` | `/api/v1/tasks/{id}` | Get task details |
| `DELETE` | `/api/v1/tasks/{id}` | Delete a task |
| `GET` | `/api/v1/workers/` | Worker pool status |
| `POST` | `/api/v1/workers/start` | Start worker pool |
| `GET` | `/api/v1/system/info` | System info |
| `GET` | `/metrics` | Prometheus metrics |
| `WS` | `/ws` | Real-time events |

Interactive docs at **http://localhost:8000/docs** (Swagger UI).

---

## Configuration

All settings via environment variables (see `.env.example`):

| Variable | Default | Description |
|----------|---------|-------------|
| `ADB_PATH` | `adb` | Path to ADB binary |
| `API_HOST` | `0.0.0.0` | API bind address |
| `API_PORT` | `8000` | API port |
| `JWT_SECRET_KEY` | — | JWT signing secret |
| `MAX_WORKERS` | `10` | Max worker threads |
| `TEMPLATE_MATCH_THRESHOLD` | `0.85` | OpenCV match confidence |
| `LOG_LEVEL` | `INFO` | Logging level |

---

## Monitoring

- **Prometheus** scrapes `/metrics` every 15s
- **Grafana** auto-provisions the "PhoneFarming — Device Farm Overview" dashboard
- **Alertmanager** fires on: device disconnect, queue backlog, high failure rate

---

## Project Structure

```
PhoneFarming/
├── src/
│   ├── adb/           # ADB client, input, screenshots, file/app management
│   ├── api/           # FastAPI app, routes, schemas, WebSocket, auth middleware
│   ├── automation/    # Appium client, UI actions, task scripts, human behavior
│   ├── core/          # Config, exceptions
│   ├── dashboard/     # HTML/JS/CSS web dashboard
│   ├── device_manager/# Discovery, health check, state machine, auto-reconnect
│   ├── monitoring/    # Prometheus metrics, alerts, logging
│   ├── network/       # JWT auth, API keys, master client
│   ├── queue/         # Task models, priority queue, scheduler
│   ├── vision/        # Template matching, OCR, image preprocessing
│   └── worker/        # Device worker, worker pool, task reporter
├── deploy/
│   ├── k8s/           # Kubernetes manifests (master, worker, redis, prometheus, HPA)
│   ├── grafana/       # Dashboard provisioning
│   ├── prometheus/    # Prometheus config + alert rules
│   ├── alertmanager/  # Alertmanager config
│   └── emulator/      # Android emulator Dockerfile for K8s pods
├── tests/             # pytest test suite (13 test files)
├── Dockerfile         # Master controller image
├── Dockerfile.worker  # Worker node image
├── docker-compose.yml # Local multi-container stack
└── main.py            # Application entry point
```

---

## License
## License
## License

See [LICENSE](LICENSE).
>>>>>>> Stashed changes
>>>>>>> Stashed changes
>>>>>>> Stashed changes
