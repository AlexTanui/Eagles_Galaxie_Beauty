"""Face detection and cheek localisation.

Uses OpenCV's YuNet detector (a small CNN, models/face_detection_yunet_2023mar.onnx,
MIT licence, from github.com/opencv/opencv_zoo). YuNet was chosen over Haar
cascades because it stays reliable on deep skin tones and in uneven light,
and it returns five landmarks (eyes, nose tip, mouth corners) that let us
place the cheek patches precisely.

If OpenCV or the model is unavailable, detect_faces() returns [] and the
sampler falls back to the tapped point or the centre of the photo.
"""
from __future__ import annotations

import logging
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

import numpy as np

log = logging.getLogger(__name__)

MODEL_PATH = Path(__file__).resolve().parents[1] / "models" / "face_detection_yunet_2023mar.onnx"
SCORE_THRESHOLD = 0.7

Point = Tuple[float, float]
Box = Tuple[int, int, int, int]  # x0, y0, x1, y1 in pixels, end exclusive


@dataclass
class Face:
    box: Box
    eyes: Tuple[Point, Point]  # image-left eye first
    nose: Point
    mouth: Tuple[Point, Point]  # image-left corner first
    score: float

    @property
    def width(self) -> int:
        return self.box[2] - self.box[0]

    @property
    def area(self) -> int:
        return self.width * (self.box[3] - self.box[1])


_detector = None
_detector_failed = False
# A YuNet detector object is not safe to share between threads.
_lock = threading.Lock()


def _get_detector():
    global _detector, _detector_failed
    if _detector is None and not _detector_failed:
        try:
            import cv2

            _detector = cv2.FaceDetectorYN.create(str(MODEL_PATH), "", (320, 320), SCORE_THRESHOLD)
        except Exception:  # missing cv2, missing model file, bad build
            log.exception("Face detection unavailable; falling back to tap/centre sampling")
            _detector_failed = True
    return _detector


def detect_faces(rgb: np.ndarray) -> List[Face]:
    """rgb: HxWx3 array (0..255). Returns faces, largest first."""
    detector = _get_detector()
    if detector is None:
        return []
    h, w, _ = rgb.shape
    bgr = np.ascontiguousarray(rgb[..., ::-1], dtype=np.uint8)
    with _lock:
        detector.setInputSize((w, h))
        _, raw = detector.detect(bgr)
    if raw is None:
        return []

    faces = []
    for row in raw:
        x, y, bw, bh = row[:4]
        lm = row[4:14].reshape(5, 2)
        eyes = sorted([tuple(lm[0]), tuple(lm[1])])
        mouth = sorted([tuple(lm[3]), tuple(lm[4])])
        faces.append(
            Face(
                box=(max(int(x), 0), max(int(y), 0), min(int(x + bw), w), min(int(y + bh), h)),
                eyes=(eyes[0], eyes[1]),
                nose=tuple(lm[2]),
                mouth=(mouth[0], mouth[1]),
                score=float(row[14]),
            )
        )
    return sorted(faces, key=lambda f: f.area, reverse=True)


def _clip_box(cx: float, cy: float, half_w: float, half_h: float, shape) -> Optional[Box]:
    h, w = shape[:2]
    x0, x1 = int(max(cx - half_w, 0)), int(min(cx + half_w + 1, w))
    y0, y1 = int(max(cy - half_h, 0)), int(min(cy + half_h + 1, h))
    if x1 - x0 < 4 or y1 - y0 < 4:
        return None
    return (x0, y0, x1, y1)


def cheek_regions(face: Face, shape) -> List[Box]:
    """Two cheek patches: below each eye, level with the nose tip, nudged outward.

    This keeps clear of under-eye shadow, nostrils, lips and the hairline.
    """
    (lx, ly), (rx, ry) = face.eyes
    eye_dist = float(np.hypot(rx - lx, ry - ly))
    if eye_dist < 8:
        return []
    nx, ny = face.nose
    mid_x = (lx + rx) / 2
    half = eye_dist * 0.2

    boxes = []
    for (ex, ey), (mx, my) in zip(face.eyes, face.mouth):
        outward = 1 if ex > mid_x else -1
        cx = ex + outward * eye_dist * 0.08
        # Halfway between the eye and the mouth corner, at least level with the nose tip.
        cy = max(ey + (my - ey) * 0.55, ny)
        box = _clip_box(cx, cy, half, half * 0.85, shape)
        if box:
            boxes.append(box)
    return boxes
