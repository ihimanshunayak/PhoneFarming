# Dashboard

A web interface used to control the automation system.

## Features

device monitoring
task execution
logs
screen preview
device control

## Stack

React
Vue
NextJS

Dashboard — UX & API contract
Goals

Device inventory view (status, model, worker).

Task management (create/edit/schedule/cancel).

Logs & live screen preview.

Access control & user sessions.

Suggested Stack

Frontend: React / Next.js (fast), WebSocket for live updates.

Backend API: FastAPI (Python) or Node.js (Express) — expose REST for CRUD + WebSocket events.

Authentication: JWT or OAuth2 for team accounts.

Features

Device grid with thumbnail, status, clickable to live view (scrcpy/minicap).

Bulk task creator (upload CSV) + task templates.

Worker health charts (Prometheus + Grafana integration).

Reference implementations: STF UI patterns (device grid + streaming), agoda android-farm charts.