import cv2
import numpy as np
from ultralytics import YOLO
from paddleocr import PaddleOCR
from config import YOLO_MODEL, OCR_LANG, VEHICLE_CLASSES, VEHICLE_MIN_CONF, PLATE_MIN_CONF, INFER_WIDTH
import os

_yolo_vehicle: YOLO | None = None   # standard COCO model for vehicles
_yolo_plate: YOLO | None = None     # plate-specific model (or fallback)
_ocr: PaddleOCR | None = None

_VEHICLE_NAMES = {2: "Car", 3: "Motorcycle", 5: "Bus", 7: "Truck"}


def _load_yolo(candidates: list[str]) -> YOLO:
    for name in candidates:
        try:
            model = YOLO(name)
            print(f"[detector] Loaded model: {name}")
            return model
        except Exception as e:
            print(f"[detector] Skipping {name}: {e}")
    raise RuntimeError(f"No YOLO model could be loaded from: {candidates}")


def _get_vehicle_yolo() -> YOLO:
    global _yolo_vehicle
    if _yolo_vehicle is None:
        _yolo_vehicle = _load_yolo(["yolov8n.pt", "yolov5nu.pt"])
        dummy = np.zeros((480, 640, 3), dtype=np.uint8)
        _yolo_vehicle(dummy, verbose=False, imgsz=INFER_WIDTH, classes=VEHICLE_CLASSES)
    return _yolo_vehicle


def _get_plate_yolo() -> YOLO:
    global _yolo_plate
    if _yolo_plate is None:
        candidates = ([YOLO_MODEL] if os.path.exists(YOLO_MODEL) else []) + ["yolov8n.pt"]
        _yolo_plate = _load_yolo(candidates)
        dummy = np.zeros((480, 640, 3), dtype=np.uint8)
        _yolo_plate(dummy, verbose=False, imgsz=INFER_WIDTH)
    return _yolo_plate


def _get_ocr() -> PaddleOCR:
    global _ocr
    if _ocr is None:
        import logging
        import warnings
        logging.getLogger("ppocr").setLevel(logging.ERROR)
        logging.getLogger("paddle").setLevel(logging.ERROR)
        warnings.filterwarnings("ignore", category=UserWarning, module="paddle")
        _ocr = PaddleOCR(use_angle_cls=False, lang=OCR_LANG)
    return _ocr


def _resize_for_infer(frame: np.ndarray) -> tuple[np.ndarray, float]:
    h, w = frame.shape[:2]
    scale = INFER_WIDTH / w
    small = cv2.resize(frame, (INFER_WIDTH, int(h * scale)), interpolation=cv2.INTER_LINEAR)
    return small, scale


def _preprocess_plate(crop: np.ndarray) -> np.ndarray:
    """Sharpen and enhance contrast on the plate crop for better OCR."""
    # Upscale 2x
    crop = cv2.resize(crop, (crop.shape[1] * 2, crop.shape[0] * 2), interpolation=cv2.INTER_CUBIC)
    # Convert to grayscale for CLAHE
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(4, 4))
    gray = clahe.apply(gray)
    # Unsharp mask for crisp edges
    blur = cv2.GaussianBlur(gray, (0, 0), 3)
    sharp = cv2.addWeighted(gray, 1.8, blur, -0.8, 0)
    # Back to BGR for PaddleOCR
    return cv2.cvtColor(sharp, cv2.COLOR_GRAY2BGR)


def _ocr_plate(crop: np.ndarray) -> str:
    processed = _preprocess_plate(crop)
    ocr = _get_ocr()
    result = ocr.ocr(processed, cls=False)
    texts = []
    if result and result[0]:
        for line in result[0]:
            text, score = line[1]
            if score > 0.55:
                texts.append(text.strip().upper())
    return " ".join(texts) if texts else "UNREAD"


def _best_box(results, min_conf: float, frame_shape, scale: float, class_filter=None):
    """Extract the highest-confidence box, mapped back to original frame coords."""
    best_conf = 0.0
    best = None
    best_cls = None
    h, w = frame_shape[:2]
    inv = 1.0 / scale

    for r in results:
        for box in r.boxes:
            conf = float(box.conf[0])
            cls = int(box.cls[0])
            if conf < min_conf or conf <= best_conf:
                continue
            if class_filter and cls not in class_filter:
                continue
            x1, y1, x2, y2 = (int(v * inv) for v in box.xyxy[0])
            x1, y1 = max(0, x1), max(0, y1)
            x2, y2 = min(w, x2), min(h, y2)
            if x2 <= x1 or y2 <= y1:
                continue
            best_conf = conf
            best = (x1, y1, x2, y2)
            best_cls = cls

    return best, best_cls, best_conf


def warmup():
    """Load all models at startup so the first violation doesn't block."""
    _get_vehicle_yolo()
    _get_plate_yolo()
    _get_ocr()


def detect_vehicles(frame: np.ndarray) -> list[dict]:
    """
    Lightweight vehicle-only detection for live overlay (no plate/OCR).
    Returns list of {box, label, conf}.
    """
    small, scale = _resize_for_infer(frame)
    results = _get_vehicle_yolo()(small, verbose=False, imgsz=INFER_WIDTH, classes=VEHICLE_CLASSES)
    inv = 1.0 / scale
    h, w = frame.shape[:2]
    detections = []
    for r in results:
        for box in r.boxes:
            conf = float(box.conf[0])
            cls = int(box.cls[0])
            if conf < 0.25:   # lower threshold for live overlay
                continue
            x1, y1, x2, y2 = (int(v * inv) for v in box.xyxy[0])
            x1, y1 = max(0, x1), max(0, y1)
            x2, y2 = min(w, x2), min(h, y2)
            if x2 <= x1 or y2 <= y1:
                continue
            detections.append({
                "box": (x1, y1, x2, y2),
                "label": _VEHICLE_NAMES.get(cls, "Vehicle"),
                "conf": conf,
            })
    if detections:
        print(f"[detector] Live: {[d['label'] for d in detections]}")
    return detections


def detect(frame: np.ndarray) -> dict:
    """
    Returns:
        vehicle_type: str | None
        vehicle_box:  (x1,y1,x2,y2) | None
        plate:        str
        plate_box:    (x1,y1,x2,y2) | None
        annotated:    np.ndarray (frame with boxes drawn)
    """
    small, scale = _resize_for_infer(frame)
    annotated = frame.copy()

    # --- Vehicle detection ---
    v_results = _get_vehicle_yolo()(small, verbose=False, imgsz=INFER_WIDTH, classes=VEHICLE_CLASSES)
    v_box, v_cls, v_conf = _best_box(v_results, VEHICLE_MIN_CONF, frame.shape, scale, VEHICLE_CLASSES)
    vehicle_type = _VEHICLE_NAMES.get(v_cls) if v_cls is not None else None

    if v_box:
        x1, y1, x2, y2 = v_box
        cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 200, 255), 2)
        label = f"{vehicle_type} {v_conf:.0%}"
        cv2.putText(annotated, label, (x1, max(0, y1 - 8)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 200, 255), 2)

    # --- Plate detection ---
    # Prefer searching inside the vehicle crop if one was found
    if v_box:
        vx1, vy1, vx2, vy2 = v_box
        region = frame[vy1:vy2, vx1:vx2]
        if region.size > 0:
            r_small, r_scale = _resize_for_infer(region)
            p_results = _get_plate_yolo()(r_small, verbose=False, imgsz=INFER_WIDTH)
            p_box_local, _, p_conf = _best_box(p_results, PLATE_MIN_CONF, region.shape, r_scale)
            if p_box_local:
                # Translate coords back to full frame
                px1 = p_box_local[0] + vx1
                py1 = p_box_local[1] + vy1
                px2 = p_box_local[2] + vx1
                py2 = p_box_local[3] + vy1
                p_box = (px1, py1, px2, py2)
            else:
                p_box = None
        else:
            p_box = None
    else:
        # Fall back to full frame
        p_results = _get_plate_yolo()(small, verbose=False, imgsz=INFER_WIDTH)
        p_box, _, p_conf = _best_box(p_results, PLATE_MIN_CONF, frame.shape, scale)

    plate = "UNREAD"
    if p_box:
        px1, py1, px2, py2 = p_box
        crop = frame[py1:py2, px1:px2]
        if crop.size > 0:
            plate = _ocr_plate(crop)
        cv2.rectangle(annotated, (px1, py1), (px2, py2), (0, 255, 80), 2)
        cv2.putText(annotated, plate, (px1, max(0, py1 - 8)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 80), 2)

    return {
        "vehicle_type": vehicle_type,
        "vehicle_box": v_box,
        "plate": plate,
        "plate_box": p_box,
        "annotated": annotated,
    }
