# 🛡️ Vision XC — Real-Time Smart Surveillance System

A production-grade AI surveillance platform that detects, tracks, counts, and alerts from live video streams.

---

## ✨ Features

| Feature | Details |
|---|---|
| **Real-time Detection** | People, cars, trucks, buses, motorcycles via YOLOv8 |
| **Multi-Object Tracking** | Persistent IDs across frames using ByteTrack (Kalman + IoU) |
| **Entry / Exit Counting** | Virtual crossing line — live IN / OUT totals |
| **Smart Alerts** | Loitering, crowding, off-hours motion, stopped vehicles |
| **Live Browser Stream** | MJPEG over HTTP — zero-plugin, works in any browser |
| **Camera Sources** | Webcam, RTSP stream URL, or uploaded MP4/AVI video |
| **Dashboard** | Dark enterprise UI — metrics, alert feed, FPS display |
| **Docker Ready** | Single `docker compose up` to run everything |

---

## 🚀 Quick Start (Local — Recommended)

### Prerequisites

- Python 3.10+
- Node.js 18+
- A webcam **or** an MP4 video file **or** an RTSP stream URL

---

### 1. Backend

```bash
cd vision-xc/backend

# Create virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# Install dependencies (YOLO downloads model weights automatically)
pip install -r requirements.txt

# Copy and edit config (optional)
cp .env.example .env

# Start FastAPI server
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

The server will download `yolov8n.pt` (~6 MB) on first run if not cached.

Open http://localhost:8000/docs for the interactive API explorer.

---

### 2. Frontend

```bash
cd vision-xc/frontend

# Install dependencies
npm install

# Copy and edit config (optional)
cp .env.local.example .env.local

# Start dev server
npm run dev
```

Open **http://localhost:3000**

---

### 3. Use the Dashboard

1. Choose **Webcam**, **RTSP**, or **Upload** a video file
2. Click **Start Stream**
3. Watch the live feed with bounding boxes and IDs
4. Monitor the metrics panel and alert feed in real time

---

## 🐳 Docker Compose

```bash
cd sentinel-ai
docker compose up --build
```

- Frontend → http://localhost:3000
- Backend  → http://localhost:8000

> **Webcam in Docker**: Uncomment the device mount in `docker-compose.yml` and ensure the host device path is correct.

---

## 📁 Project Structure

```
vision-xc/
├── backend/
│   ├── main.py          # FastAPI app + REST endpoints
│   ├── detector.py      # YOLOv8 detection wrapper
│   ├── tracker.py       # ByteTrack multi-object tracker (Kalman + IoU)
│   ├── counter.py       # Virtual line crossing counter
│   ├── alerts.py        # Anomaly detection engine
│   ├── stream.py        # Video capture pipeline + MJPEG streaming
│   ├── config.py        # Environment-based configuration
│   ├── requirements.txt
│   ├── .env.example
│   └── Dockerfile
├── frontend/
│   ├── app/
│   │   ├── page.tsx
│   │   ├── layout.tsx
│   │   ├── globals.css
│   │   ├── lib/api.ts          # Typed API client
│   │   ├── hooks/useVision.ts
│   │   └── components/
│   │       ├── Dashboard.tsx
│   │       ├── StatusBar.tsx
│   │       ├── VideoFeed.tsx
│   │       ├── Metrics.tsx
│   │       ├── Alerts.tsx
│   │       ├── CameraForm.tsx
│   │       └── ConfigPanel.tsx
│   ├── package.json
│   ├── tailwind.config.ts
│   ├── next.config.js
│   └── Dockerfile
├── docker-compose.yml
└── README.md
```

---

## ⚙️ Configuration

Edit `backend/.env` (copy from `.env.example`):

| Variable | Default | Description |
|---|---|---|
| `YOLO_MODEL` | `yolov8n.pt` | Model size: n/s/m/l/x (larger = more accurate, slower) |
| `CONFIDENCE_THRESHOLD` | `0.45` | Detection confidence 0–1 |
| `LOITERING_SECONDS` | `10` | Seconds before loitering alert |
| `CROWD_THRESHOLD` | `8` | People count to trigger crowd alert |
| `STOPPED_VEHICLE_SECONDS` | `15` | Seconds before stopped vehicle alert |
| `CROSSING_LINE_POSITION` | `0.5` | Line height as fraction of frame (0–1) |
| `OFF_HOURS_START` | `22` | Off-hours window start (24h) |
| `OFF_HOURS_END` | `6` | Off-hours window end (24h) |
| `STREAM_FPS` | `20` | Target streaming FPS |
| `STREAM_QUALITY` | `85` | JPEG encode quality (1–100) |

---

## 🔌 API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Backend + model status |
| `POST` | `/camera/start` | Start stream: `{source_type, source}` |
| `POST` | `/camera/stop` | Stop active stream |
| `POST` | `/camera/upload` | Upload + stream a video file |
| `GET` | `/metrics` | Live metrics JSON |
| `GET` | `/alerts?limit=50` | Recent alerts list |
| `GET` | `/stream` | MJPEG video stream |
| `GET` | `/config` | Current configuration |
| `GET` | `/docs` | Swagger UI |

---

## 🧠 AI Pipeline

```
Frame → Resize → YOLOv8 Inference → ByteTrack
      → Line Crossing Counter → Anomaly Rules
      → Draw Overlays → MJPEG Encode → Browser
```

**Tracking**: Kalman filter predicts position between frames. Hungarian algorithm (via `scipy` or `lap`) matches detections to tracks by IoU. Unmatched detections spawn new tracks.

**Alerts**:
- **Loitering**: person visible > N seconds
- **Crowding**: > N people in frame at once (re-alerts every 30s)
- **Off-Hours**: motion detected in configured time window
- **Stopped Vehicle**: vehicle stationary > N seconds (position variance check)

---

## 🚀 Performance Tips

| Tip | Effect |
|---|---|
| Use `yolov8n.pt` (nano) | Fastest — 20+ FPS on CPU |
| Use `yolov8s.pt` (small) | Better accuracy, ~15 FPS CPU |
| Enable GPU (CUDA) | 60+ FPS with any model |
| Lower `STREAM_QUALITY` | Reduces bandwidth |
| Lower `STREAM_FPS` | Reduces CPU load |

---

## ☁️ Deployment

**Railway / Render**: Push repo, set `NEXT_PUBLIC_API_URL` env var to backend URL.

**AWS**: Use ECR + ECS or EC2. Add a load balancer for the MJPEG stream.

**GPU**: Uncomment the NVIDIA device in `docker-compose.yml` and install `nvidia-container-toolkit`.

---

## 📄 License

MIT — build freely, deploy commercially.


File Role
main.py FastAPI app with all 7 REST endpoints + lifespan model loading
detector.py YOLOv8 wrapper — detects persons, cars, trucks, buses, motorcycles
tracker.py Full ByteTrack implementation — Kalman filter + Hungarian algorithm IoU matching, persistent IDs
counter.py Virtual line crossing logic — IN/OUT counting per tracked object
alerts.py 4 alert rules: loitering, crowding, off-hours motion, stopped vehicle
stream.py Threaded capture pipeline → YOLO → track → annotate → MJPEG encode
config.py All settings via .env file

Frontend (/frontend) — Next.js 14 Dashboard
File Role 
components/Dashboard.tsx Main layout — 3-column responsive grid
components/VideoFeed.tsx MJPEG <img> stream with LIVE badge, FPS, corner brackets, fullscreen, auto-retry
components/Metrics.tsx 5 live metric cards with Orbitron font and FPS bar
components/Alerts.tsx Severity-coloured scrollable alert feed
components/CameraForm.tsx Webcam / file upload / RTSP switcher with file drag area
components/StatusBar.tsx Sticky header with backend/model/stream status pills
hooks/useVision.ts Polling hook — metrics every 1.5s, alerts every 3s
lib/api.ts Fully typed API client

DevOps

docker-compose.yml — single command brings up both services
backend/Dockerfile + frontend/Dockerfile
.env.example with every configurable value documented

