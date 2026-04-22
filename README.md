# Noise Plate Detector

Detects loud vehicles (horns, exhausts) via audio threshold, captures a snapshot from an RTSP camera, and reads the license plate using YOLO + PaddleOCR.

- **Backend** — FastAPI + Python (`/backend`)
- **Frontend** — Next.js 14 + Tailwind CSS (`/frontend`)

---

## Prerequisites

| Tool | Version |
|------|---------|
| Python | 3.11+ |
| Node.js | 18+ |
| ffmpeg | any recent |
| Docker + Docker Compose | optional, for containerized run |

---

## Running with Docker Compose (recommended)

1. Copy and set your RTSP camera URL:

   ```bash
   cp .env.example .env   # or create .env manually
   ```

   `.env` contents:
   ```
   RTSP_URL=rtsp://user:pass@192.168.x.x:554/stream1
   ```

2. Start both services:

   ```bash
   docker compose up --build
   ```

3. Open the app at `http://localhost:3000`

The backend API is available at `http://localhost:8000`.

---

## Running Manually

### Backend

```bash
cd backend
pip install -r requirements.txt
```

Place your YOLO model at `backend/models/best.pt`.

If needed, edit `config.py` to set:
- `RTSP_URL` — your camera stream URL
- `DB_THRESHOLD` — noise level (dB) that triggers a violation (default `99.0`)
- `COOLDOWN_SECONDS` — minimum seconds between violations (default `5`)

Start the server (must be run from inside the `backend/` directory):

```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Backend runs at `http://localhost:8000`.

#### Backend API endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check + current dB level |
| GET | `/violations` | All logged violations |
| GET | `/mjpeg` | Live MJPEG camera stream |
| WS | `/ws` | Real-time audio + violation events |
| GET | `/snapshots/<file>` | Violation snapshot images |
| GET | `/audio-debug` | Raw audio diagnostics |

---

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at `http://localhost:3000`.

For a production build:

```bash
npm run build
npm start
```

---

## Project Structure

```
noise-plate-detector/
├── backend/
│   ├── main.py          # FastAPI app, WebSocket, violation loop
│   ├── audio.py         # ffmpeg audio capture + dB calculation
│   ├── video.py         # RTSP frame capture
│   ├── detector.py      # YOLO vehicle + plate detection, PaddleOCR
│   ├── logger.py        # CSV + snapshot logging
│   ├── config.py        # All tuneable settings
│   ├── models/          # Place best.pt here
│   ├── violators/       # Saved snapshots (auto-created)
│   └── requirements.txt
├── frontend/
│   ├── app/             # Next.js app router pages
│   ├── hooks/           # React hooks
│   └── package.json
└── docker-compose.yml
```
