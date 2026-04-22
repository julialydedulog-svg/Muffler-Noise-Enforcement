import csv
import os
import cv2
import numpy as np
from datetime import datetime
from config import LOG_FILE, SNAPSHOT_DIR

os.makedirs(SNAPSHOT_DIR, exist_ok=True)

_HEADERS = ["Timestamp", "Decibel_Level", "Vehicle_Type", "Plate_Number", "Image_Path"]


def _ensure_csv():
    if not os.path.exists(LOG_FILE):
        with open(LOG_FILE, "w", newline="") as f:
            csv.writer(f).writerow(_HEADERS)


def log_violation(db: float, plate: str, vehicle_type: str | None, frame: np.ndarray) -> dict:
    _ensure_csv()
    ts = datetime.now()
    ts_str = ts.strftime("%Y-%m-%dT%H:%M:%S")
    filename = f"plate_{ts.strftime('%Y%m%d-%H%M%S')}.jpg"
    image_path = os.path.join(SNAPSHOT_DIR, filename)
    cv2.imwrite(image_path, frame, [cv2.IMWRITE_JPEG_QUALITY, 92])
    with open(LOG_FILE, "a", newline="") as f:
        csv.writer(f).writerow([ts_str, round(db, 2), vehicle_type or "Unknown", plate, image_path])
    return {
        "timestamp": ts_str,
        "db": round(db, 2),
        "vehicle_type": vehicle_type or "Unknown",
        "plate": plate,
        "image_path": image_path,
    }


def get_all_violations() -> list[dict]:
    _ensure_csv()
    rows = []
    with open(LOG_FILE, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append({
                "type": "violation",
                "timestamp": row["Timestamp"],
                "db": float(row["Decibel_Level"]),
                "vehicle_type": row["Vehicle_Type"],
                "plate": row["Plate_Number"],
                "image_path": row["Image_Path"],
            })
    return list(reversed(rows))
