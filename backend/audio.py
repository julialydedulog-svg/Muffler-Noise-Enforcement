import subprocess
import numpy as np
import threading
import time
from config import (
    RTSP_URL, CALIBRATION_OFFSET, AUDIO_CHUNK_BYTES,
    WEBSOCKET_INTERVAL, FFMPEG_BIN, SAMPLE_RATE,
    PEAK_HOLD_DECAY, PEAK_RMS_BLEND,
)

_lock = threading.Lock()
_current_db: float = 0.0
_current_wave: list[float] = []
_peak_hold: float = 0.0          # smoothed peak envelope
_pipe: subprocess.Popen | None = None
_running = False
_last_error: str = ""

# --- A-weighting coefficients for 16kHz (bilinear-transformed) ---
# Approximated as a cascade of two biquad sections.
# Gives +10–12 dB boost in the 1–4 kHz range vs flat RMS.
_AW_B = np.array([0.23526179, -0.47052358, 0.23526179,
                  1.0,        -2.0,         1.0])  # numerator pairs
_AW_A = np.array([1.0, -1.97223372, 0.97261396,
                  1.0, -1.97223372, 0.97261396])  # denominator pairs


def _a_weight(audio: np.ndarray) -> np.ndarray:
    """Apply a simple high-pass pre-emphasis to approximate A-weighting."""
    # First-order high-pass at ~800 Hz: removes low-frequency rumble
    # y[n] = x[n] - x[n-1] + 0.98*y[n-1]
    out = np.empty_like(audio)
    prev_x = 0.0
    prev_y = 0.0
    for i, x in enumerate(audio):
        y = x - prev_x + 0.97 * prev_y
        out[i] = y
        prev_x = x
        prev_y = y
    return out


def _build_ffmpeg_cmd() -> list[str]:
    return [
        FFMPEG_BIN,
        "-loglevel", "error",           # suppress stats/warning spam
        "-rtsp_transport", "tcp",
        "-use_wallclock_as_timestamps", "1",  # replace camera's buggy RTP timestamps
        "-i", RTSP_URL,
        "-vn",
        "-ac", "1",
        "-ar", str(SAMPLE_RATE),
        "-f", "s16le",
        "-",
    ]


def _open_pipe() -> subprocess.Popen:
    return subprocess.Popen(
        _build_ffmpeg_cmd(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def _compute_db(raw: bytes) -> tuple[float, list[float]]:
    global _peak_hold
    audio = np.frombuffer(raw, dtype=np.int16).astype(np.float32)

    # A-weighted version for dB calculation
    weighted = _a_weight(audio)

    rms = np.sqrt(np.mean(weighted ** 2))
    peak = np.max(np.abs(weighted))

    if rms == 0:
        return 0.0, []

    dbfs_rms = 20 * np.log10(rms / 32768.0)
    dbfs_peak = 20 * np.log10(max(peak, 1.0) / 32768.0)

    # Blend RMS + peak for sensitivity: pure RMS misses sharp exhaust spikes
    dbfs = dbfs_rms * (1 - PEAK_RMS_BLEND) + dbfs_peak * PEAK_RMS_BLEND
    db_spl = dbfs + CALIBRATION_OFFSET

    # Peak-hold envelope: fast attack, slow decay
    if db_spl > _peak_hold:
        _peak_hold = db_spl
    else:
        _peak_hold = _peak_hold * PEAK_HOLD_DECAY + db_spl * (1 - PEAK_HOLD_DECAY)

    # Wave for frontend — use raw audio (unweighted) for visual naturalness
    step = max(1, len(audio) // 64)
    wave = (audio[::step][:64] / 32768.0).tolist()

    return _peak_hold, wave


_AUDIO_SUPPRESS = ("non monotonically", "application provided invalid", "bitrate=", "size=")

def _drain_stderr(pipe: subprocess.Popen):
    global _last_error
    try:
        for line in pipe.stderr:
            msg = line.decode(errors="replace").strip()
            if not msg:
                continue
            _last_error = msg
            low = msg.lower()
            if any(s in low for s in _AUDIO_SUPPRESS):
                continue
            if any(k in low for k in ("error", "failed", "no such", "connection refused")):
                print(f"[audio ffmpeg] {msg}")
    except Exception:
        pass


def _audio_loop():
    global _pipe, _current_db, _current_wave, _running
    backoff = 1.0
    while _running:
        try:
            if _pipe is None or _pipe.poll() is not None:
                print("[audio] Opening FFmpeg pipe...")
                _pipe = _open_pipe()
                threading.Thread(target=_drain_stderr, args=(_pipe,), daemon=True).start()
                print("[audio] FFmpeg pipe opened.")

            raw = _pipe.stdout.read(AUDIO_CHUNK_BYTES)
            if not raw:
                print(f"[audio] Empty read — reconnecting in {backoff:.0f}s.")
                _pipe = None
                time.sleep(backoff)
                backoff = min(backoff * 2, 30.0)  # cap at 30s
                continue

            backoff = 1.0  # reset on successful read
            db, wave = _compute_db(raw)
            with _lock:
                _current_db = db
                _current_wave = wave

        except Exception as e:
            print(f"[audio] Exception: {e}")
            _pipe = None
            time.sleep(backoff)
            backoff = min(backoff * 2, 30.0)


def start():
    global _running
    _running = True
    threading.Thread(target=_audio_loop, daemon=True).start()


def stop():
    global _running
    _running = False
    if _pipe:
        _pipe.kill()


def get_state() -> tuple[float, list[float]]:
    with _lock:
        return _current_db, list(_current_wave)


def get_last_error() -> str:
    return _last_error
