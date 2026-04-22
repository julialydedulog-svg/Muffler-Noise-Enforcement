import shutil

RTSP_URL = "rtsp://admin1:admin123@192.168.8.46:554/stream1"
DB_THRESHOLD = 99.0
COOLDOWN_SECONDS = 5
CALIBRATION_OFFSET = 100.0
SNAPSHOT_DIR = "violators/"
LOG_FILE = "violators.csv"
YOLO_MODEL = "models/best.pt"
OCR_LANG = "en"
HLS_DIR = "/tmp/stream"

FFMPEG_BIN = shutil.which("ffmpeg") or r"C:\ffmpeg\bin\ffmpeg.exe"
HLS_URL_PATH = "/stream/output.m3u8"

# Audio
AUDIO_CHUNK_BYTES = 256       # ~8ms of audio at 16kHz
SAMPLE_RATE = 16000
WEBSOCKET_INTERVAL = 0.033    # 30 updates/sec

# Sound sensitivity
# Peak-hold decay per update (0.85 = fast drop, 0.97 = slow drop)
PEAK_HOLD_DECAY = 0.92
# Weight between RMS (0.0) and peak (1.0) — higher = more sensitive to spikes
PEAK_RMS_BLEND = 0.6

# Vehicle detection — YOLO COCO class IDs
# 2=car, 3=motorcycle, 5=bus, 7=truck
VEHICLE_CLASSES = [2, 3, 5, 7]
VEHICLE_MIN_CONF = 0.35

# Plate detection
PLATE_MIN_CONF = 0.4
INFER_WIDTH = 640
