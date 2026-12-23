"""Find faces and compare them, using two small OpenCV models.

YuNet finds where the faces are. SFace turns each face into 128 numbers.
Two photos of the same person give similar numbers.
"""
import threading
from pathlib import Path

import cv2
import numpy as np

from .download import ensure_model

MODELS = Path(__file__).resolve().parent.parent / "models"
SAME_PERSON = 0.363  # the cosine threshold OpenCV publishes for SFace
DETECT_SIZE = 1280   # longest side used when looking for faces


class FaceFinder:
    def __init__(self):
        self._detector = cv2.FaceDetectorYN.create(
            str(MODELS / "face_detection_yunet_2023mar.onnx"), "", (320, 320), 0.8)
        self._recognizer = cv2.FaceRecognizerSF.create(
            str(ensure_model(MODELS / "face_recognition_sface_2021dec.onnx")), "")
        self._lock = threading.Lock()  # the models are shared by all visitors

    def faces(self, image):
        """Return one unit-length vector per face, largest face first."""
        scale = min(1.0, DETECT_SIZE / max(image.shape[:2]))
        if scale < 1.0:
            image = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        height, width = image.shape[:2]
        with self._lock:
            self._detector.setInputSize((width, height))
            _, found = self._detector.detect(image)
            if found is None:
                return []
            found = sorted(found, key=lambda f: f[2] * f[3], reverse=True)
            vectors = [
                self._recognizer.feature(self._recognizer.alignCrop(image, face)).flatten().copy()
                for face in found
            ]
        return [v / np.linalg.norm(v) for v in vectors]


def is_match(selfie, photo_faces, threshold=SAME_PERSON):
    """True if any face in the photo is the person in the selfie."""
    return any(float(np.dot(selfie, face)) >= threshold for face in photo_faces)
