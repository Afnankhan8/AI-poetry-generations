import os
import cv2
import json
import numpy as np
from PIL import Image
from dotenv import load_dotenv
from sklearn.cluster import KMeans
from collections import Counter

try:
    from google import genai
    from google.genai import types
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False
    print("⚠️ Google GenAI not installed — will use local color detection only.")


# ---------------------------------------------------------------------
# ProfessionalColorDetector (Main Class)
# ---------------------------------------------------------------------
class ProfessionalColorDetector:
    """
    Professional Shirt Color Detector
    - Uses Gemini API if available for accurate real-world color detection
    - Falls back to advanced OpenCV+KMeans detection if API unavailable
    """

    def __init__(self, api_key=None):
        load_dotenv()
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")

        if self.api_key and GEMINI_AVAILABLE:
            try:
                self.client = genai.Client(api_key=self.api_key)
                self.model = "gemini-2.5-flash"
                print("✅ Gemini API initialized successfully for color detection.")
            except Exception as e:
                print(f"⚠️ Gemini init failed, falling back to local detection: {e}")
                self.client = None
        else:
            self.client = None

    # -------------------------------------------------------------
    # 1️⃣ Local color detection (OpenCV fallback)
    # -------------------------------------------------------------
    def _local_color_detection(self, image, mask=None):
        """Detect dominant shirt color using OpenCV + KMeans."""
        if mask is not None:
            image = cv2.bitwise_and(image, image, mask=mask)

        # Convert to HSV and flatten non-dark pixels
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        h, s, v = cv2.split(hsv)
        nonzero = v > 40
        pixels = hsv[nonzero]

        if len(pixels) < 50:
            return "unknown,#000000,0.0"

        kmeans = KMeans(n_clusters=3, random_state=42).fit(pixels)
        cluster_centers = np.uint8(kmeans.cluster_centers_)
        dominant = cluster_centers[np.argmax(np.bincount(kmeans.labels_))]

        color_hsv = np.uint8([[dominant]])
        color_bgr = cv2.cvtColor(color_hsv, cv2.COLOR_HSV2BGR)[0][0]
        hex_color = '#%02x%02x%02x' % tuple(int(x) for x in color_bgr[::-1])

        def closest_color_name(rgb_tuple):
            import webcolors
            try:
                return webcolors.rgb_to_name(rgb_tuple)
            except ValueError:
                min_diff = float('inf')
                closest = "unknown"
                for hex_code, name in webcolors.CSS3_HEX_TO_NAMES.items():
                    r, g, b = webcolors.hex_to_rgb(hex_code)
                    diff = sum((rgb_tuple[i] - [r, g, b][i]) ** 2 for i in range(3))
                    if diff < min_diff:
                        min_diff = diff
                        closest = name
                return closest

        color_name = closest_color_name(tuple(int(x) for x in color_bgr[::-1]))
        return f"{color_name},{hex_color},1.0"

    # -------------------------------------------------------------
    # 2️⃣ Gemini API color detection (if available)
    # -------------------------------------------------------------
    def _gemini_color_detection(self, image, mask=None):
        """Use Gemini vision model for accurate shirt color detection."""
        if not self.client:
            return self._local_color_detection(image, mask)

        # Crop region (use mask if provided)
        if mask is not None:
            ys, xs = np.where(mask > 0)
            if len(xs) > 0 and len(ys) > 0:
                y1, y2 = ys.min(), ys.max()
                x1, x2 = xs.min(), xs.max()
                image = image[int(y1 + 0.2*(y2-y1)):int(y1 + 0.7*(y2-y1)), x1:x2]

        if image.size == 0:
            return "unknown,#000000,0.0"

        shirt_image_pil = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))

        response_schema = types.Schema(
            type=types.Type.OBJECT,
            properties={
                "color_name": types.Schema(
                    type=types.Type.STRING,
                    description="Main shirt color (e.g. 'Dark Blue', 'White', 'Bright Red')."
                ),
                "confidence": types.Schema(
                    type=types.Type.NUMBER,
                    description="Confidence score 0.0–1.0"
                ),
            },
            required=["color_name", "confidence"],
        )

        prompt = (
            "Analyze the person’s shirt color only. "
            "Ignore background and skin tones. "
            "Return the main color name (simple, common term)."
        )

        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=[prompt, shirt_image_pil],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=response_schema,
                ),
            )
            data = json.loads(response.text)
            color_name = data.get("color_name", "unknown")
            confidence = float(data.get("confidence", 0.0))
            # return f"{color_name},(Gemini),{confidence:.2f}"
            return color_name
        except Exception as e:
            print(f"⚠️ Gemini detection error: {e}")
            return self._local_color_detection(image, mask)

    # -------------------------------------------------------------
    # 3️⃣ Unified API for app.py
    # -------------------------------------------------------------
    def get_shirt_color(self, image, mask=None):
        """Detect shirt color using Gemini if available, else OpenCV."""
        if self.client:
            return self._gemini_color_detection(image, mask)
        else:
            return self._local_color_detection(image, mask)


# ---------------------------------------------------------------------
# Standalone Testing (optional)
# ---------------------------------------------------------------------
if __name__ == "__main__":
    TEST_IMAGE = "image_707978.png"
    if not os.path.exists(TEST_IMAGE):
        print(f"❌ Test image not found: {TEST_IMAGE}")
        exit()

    image = cv2.imread(TEST_IMAGE)
    if image is None:
        print("❌ Failed to load image.")
        exit()

    detector = ProfessionalColorDetector()
    result = detector.get_shirt_color(image)
    print(f"👕 Detected Shirt Color → {result}")
