import cv2
import os
import threading
import time
from config import RTSP_URL

_lock = threading.Lock()
_frame = None
_running = False

# Tell FFmpeg backend to skip buffering and decode as fast as possible
os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = (
    "rtsp_transport;tcp|fflags;nobuffer|flags;low_delay|max_delay;0|reorder_queue_size;0"
)


def _open_cap() -> cv2.VideoCapture:
    cap = cv2.VideoCapture(RTSP_URL, cv2.CAP_FFMPEG)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    cap.set(cv2.CAP_PROP_FPS, 30)
    return cap


def _video_loop():
    global _frame, _running
    cap = _open_cap()
    fail_count = 0
    while _running:
        # grab() fetches the next frame without decoding — drain stale frames
        ret = cap.grab()
        if not ret:
            fail_count += 1
            if fail_count >= 5:
                cap.release()
                time.sleep(1)
                cap = _open_cap()
                fail_count = 0
            continue
        fail_count = 0
        # decode only the most-recently grabbed frame
        ret, frame = cap.retrieve()
        if ret:
            with _lock:
                _frame = frame
    cap.release()


def start():
    global _running
    _running = True
    threading.Thread(target=_video_loop, daemon=True).start()


def stop():
    global _running
    _running = False


def get_frame():
    with _lock:
        return _frame.copy() if _frame is not None else None


def get_frame_ref():
    """Return a direct reference (no copy) — use only for read-only operations."""
    with _lock:
        return _frame
