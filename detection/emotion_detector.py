import os
import cv2
import time
import logging
import requests
import numpy as np
from typing import Optional, Any, Dict

logger = logging.getLogger(__name__)
logging.basicConfig(level=os.getenv("EMOTION_DETECTOR_LOG_LEVEL", "INFO"))

# Lazy/optional imports
_deepface_available = False
deepface_analyze = None
try:
    import tensorflow as tf
    import deepface
    from deepface.DeepFace import analyze as deepface_analyze
    _deepface_available = True
    logging.getLogger("deepface").setLevel(logging.ERROR)
    logger.info("DeepFace imported successfully")
except Exception as e:
    deepface_analyze = None
    _deepface_available = False
    logger.warning("DeepFace import failed: %s", e)

try:
    import mediapipe as mp
    _mp_available = True
except Exception:
    mp = None
    _mp_available = False
    logger.info("MediaPipe not installed; face cropping will be skipped")


class EmotionDetector:
    """
    Detects emotions using DeepFace locally or Azure Face API remotely.
    Returns one of: happy, sad, angry, surprised, fearful, disgusted, neutral
    """

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key
        self.azure_endpoint = os.getenv("AZURE_FACE_ENDPOINT")
        self.azure_key = os.getenv("AZURE_FACE_KEY")

        self.face_detector = None
        if _mp_available:
            try:
                self.face_detector = mp.solutions.face_detection.FaceDetection(
                    model_selection=1,
                    min_detection_confidence=float(os.getenv("MP_MIN_CONF", "0.5"))
                )
            except Exception as e:
                logger.warning("Failed to init MediaPipe face detection: %s", e)
                self.face_detector = None

        # Map DeepFace / Azure labels to standard labels
        self._map = {
            "anger": "angry",
            "angry": "angry",
            "contempt": "disgusted",
            "disgust": "disgusted",
            "disgusted": "disgusted",
            "fear": "fearful",
            "fearful": "fearful",
            "happiness": "happy",
            "happy": "happy",
            "sadness": "sad",
            "sad": "sad",
            "surprise": "surprised",
            "surprised": "surprised",
            "neutral": "neutral"
        }

    def _get_face_crop(self, image_bgr: np.ndarray) -> Optional[np.ndarray]:
        """Crop the largest face using MediaPipe; returns None if no face found"""
        if self.face_detector is None:
            return None
        try:
            img_rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
            results = self.face_detector.process(img_rgb)
            if not results or not getattr(results, "detections", None):
                return None

            h, w = image_bgr.shape[:2]
            best = None
            best_area = 0
            for det in results.detections:
                bbox = det.location_data.relative_bounding_box
                x, y = int(bbox.xmin * w), int(bbox.ymin * h)
                bw, bh = int(bbox.width * w), int(bbox.height * h)
                area = max(0, bw) * max(0, bh)
                if area > best_area:
                    best_area = area
                    best = (x, y, bw, bh)

            if best is None:
                return None

            x, y, bw, bh = best
            pad = int(0.25 * max(bw, bh))  # Slightly bigger padding for small faces
            x1, y1 = max(0, x - pad), max(0, y - pad)
            x2, y2 = min(w, x + bw + pad), min(h, y + bh + pad)
            crop = image_bgr[y1:y2, x1:x2]
            return crop if crop.size > 0 else None
        except Exception as e:
            logger.debug("Face crop failed: %s", e)
            return None

    def _post_process_emotion(self, emotions: Dict[str, Any]) -> str:
        """Determine final emotion, prioritizing 'happy' for subtle smiles"""
        if not emotions or not any(isinstance(v, (int, float)) for v in emotions.values()):
            return "neutral"

        dominant_raw = max(emotions, key=emotions.get)
        dominant_label = self._map.get(dominant_raw.lower(), "neutral")

        happy_score = emotions.get("happy", 0.0)
        neutral_score = emotions.get("neutral", 0.0)

        # Gentle smile detection
        if happy_score > 5.0 and happy_score >= (neutral_score * 0.5):
            return "happy"

        return dominant_label

    def _call_azure_face(self, image_bgr: np.ndarray) -> str:
        """Call Azure Face API; fallback to 'neutral' if fails"""
        if not self.azure_endpoint or not self.azure_key:
            return "neutral"

        url = self.azure_endpoint.rstrip("/") + "/face/v1.0/detect"
        params = {"returnFaceAttributes": "emotion", "returnFaceLandmarks": "false"}
        headers = {
            "Ocp-Apim-Subscription-Key": self.azure_key,
            "Content-Type": "application/octet-stream"
        }

        success, img_bytes = cv2.imencode(".jpg", image_bgr, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
        if not success:
            return "neutral"
        data = img_bytes.tobytes()

        for attempt in range(3):
            try:
                resp = requests.post(url, params=params, headers=headers, data=data, timeout=10)
                resp.raise_for_status()
                faces = resp.json()
                if not faces:
                    return "neutral"

                best_face = max(
                    faces,
                    key=lambda f: f.get("faceRectangle", {}).get("width", 0) *
                                  f.get("faceRectangle", {}).get("height", 0)
                )
                emotions = best_face.get("faceAttributes", {}).get("emotion", {})
                return self._post_process_emotion(emotions)

            except requests.exceptions.RequestException as e:
                logger.warning("Azure API attempt %d failed: %s", attempt + 1, e)
                time.sleep(2 ** attempt)
            except Exception as e:
                logger.error("Azure API call error: %s", e)
                return "neutral"
        return "neutral"

    def detect_emotion(self, image_bgr: np.ndarray) -> str:
        """Detect emotion using DeepFace or Azure Face API"""
        try:
            face_crop = self._get_face_crop(image_bgr)
            img_for_analysis = face_crop if face_crop is not None else image_bgr

            if _deepface_available and deepface_analyze is not None:
                try:
                    # ✅ Fixed DeepFace call for your version
                    resp = deepface_analyze(
                        img_for_analysis,
                        actions=["emotion"],
                        enforce_detection=True,
                        detector_backend=os.getenv("DEEPFACE_BACKEND", "opencv")
                    )

                    if isinstance(resp, list) and resp:
                        resp = resp[0]

                    emotions = resp.get("emotion") if isinstance(resp, dict) else None
                    if emotions and isinstance(emotions, dict):
                        return self._post_process_emotion(emotions)

                except Exception as e:
                    logger.warning("DeepFace analyze failed: %s", e)

            if self.azure_endpoint and self.azure_key:
                return self._call_azure_face(img_for_analysis)

            return "neutral"
        except Exception as e:
            logger.exception("Emotion detection error: %s", e)
            return "neutral"


# Self-test
if __name__ == "__main__":
    print("EmotionDetector module test")
    print("DeepFace available:", _deepface_available)
