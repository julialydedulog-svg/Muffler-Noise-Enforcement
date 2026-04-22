import os
# Must be set before PyTorch and PaddlePaddle load their OpenMP runtimes
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

import asyncio
import time
from contextlib import asynccontextmanager

import cv2
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles

import audio
import video
import detector
import logger
from config import DB_THRESHOLD, COOLDOWN_SECONDS

_last_violation_time: float = 0.0
_ws_clients: list[WebSocket] = []
_live_detections: list[dict] = []   # latest vehicle boxes for MJPEG overlay


@asynccontextmanager
async def lifespan(app: FastAPI):
    audio.start()
    video.start()
    try:
        await asyncio.to_thread(detector.warmup)
        print("[startup] Detector ready.")
    except Exception as e:
        print(f"[startup] Detector warmup failed: {e}")
    asyncio.create_task(_broadcast_loop())
    asyncio.create_task(_violation_loop())
    asyncio.create_task(_live_detection_loop())
    yield
    audio.stop()
    video.stop()


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs("violators", exist_ok=True)
app.mount("/snapshots", StaticFiles(directory="violators"), name="snapshots")


async def _broadcast(message: dict):
    dead = []
    for ws in _ws_clients:
        try:
            await ws.send_json(message)
        except Exception:
            dead.append(ws)
    for ws in dead:
        _ws_clients.remove(ws)


async def _broadcast_loop():
    while True:
        db, wave = await asyncio.to_thread(audio.get_state)
        await _broadcast({"type": "audio_update", "db": round(db, 2), "wave": wave})
        await asyncio.sleep(0.033)  # 30 updates/sec


async def _live_detection_loop():
    global _live_detections
    while True:
        try:
            frame = await asyncio.to_thread(video.get_frame)
            if frame is not None:
                _live_detections = await asyncio.to_thread(detector.detect_vehicles, frame)
        except Exception as e:
            print(f"[detection] ERROR: {e}")
        await asyncio.sleep(0.5)  # 2fps — enough for live overlay without hammering CPU


async def _violation_loop():
    global _last_violation_time
    while True:
        try:
            db, _ = await asyncio.to_thread(audio.get_state)
            if db >= DB_THRESHOLD:
                now = time.monotonic()
                if now - _last_violation_time >= COOLDOWN_SECONDS:
                    _last_violation_time = now
                    frame = await asyncio.to_thread(video.get_frame)
                    if frame is None:
                        print("[violation] No frame available — skipping.")
                    else:
                        result = await asyncio.to_thread(detector.detect, frame)
                        entry = await asyncio.to_thread(
                            logger.log_violation,
                            db,
                            result["plate"],
                            result["vehicle_type"],
                            result["annotated"],
                        )
                        print(f"[violation] Logged — plate={result['plate']} db={db:.1f}")
                        await _broadcast({"type": "violation", **entry})
        except Exception as e:
            print(f"[violation] ERROR: {e}")
        await asyncio.sleep(0.033)


def _draw_detections(frame: cv2.typing.MatLike) -> cv2.typing.MatLike:
    detections = _live_detections
    if not detections:
        return frame
    out = frame.copy()
    for d in detections:
        x1, y1, x2, y2 = d["box"]
        label = f"{d['label']} {d['conf']:.0%}"
        cv2.rectangle(out, (x1, y1), (x2, y2), (0, 255, 65), 2)
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
        cv2.rectangle(out, (x1, max(0, y1 - th - 8)), (x1 + tw + 4, y1), (0, 255, 65), -1)
        cv2.putText(out, label, (x1 + 2, max(0, y1 - 4)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)
    return out


def _mjpeg_generator():
    last_frame = None
    while True:
        frame = video.get_frame_ref()
        if frame is None or frame is last_frame:
            time.sleep(0.001)
            continue
        last_frame = frame
        annotated = _draw_detections(frame)
        ok, buf = cv2.imencode(".jpg", annotated, [cv2.IMWRITE_JPEG_QUALITY, 70])
        if not ok:
            continue
        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n"
            + buf.tobytes()
            + b"\r\n"
        )


@app.get("/mjpeg")
def mjpeg_stream():
    return StreamingResponse(
        _mjpeg_generator(),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    _ws_clients.append(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        if ws in _ws_clients:
            _ws_clients.remove(ws)


@app.get("/violations")
async def get_violations():
    return await asyncio.to_thread(logger.get_all_violations)


@app.get("/health")
async def health():
    db, _ = await asyncio.to_thread(audio.get_state)
    return {"status": "ok", "db": round(db, 2)}


@app.get("/detections-debug")
async def detections_debug():
    return {"count": len(_live_detections), "detections": [
        {"label": d["label"], "conf": round(d["conf"], 2)} for d in _live_detections
    ]}


@app.get("/audio-debug")
async def audio_debug():
    db, wave = await asyncio.to_thread(audio.get_state)
    return {
        "db": round(db, 2),
        "wave_samples": len(wave),
        "last_ffmpeg_error": audio.get_last_error(),
    }
