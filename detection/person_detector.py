import cv2
import numpy as np
import mediapipe as mp

class PersonDetector:
    def __init__(self):
        """
        Initialize the MediaPipe SelfieSegmentation model.
        model_selection = 1 → General model for varied environments (not just close-up).
        """
        self.mp_selfie_segmentation = mp.solutions.selfie_segmentation
        self.segmentation = self.mp_selfie_segmentation.SelfieSegmentation(model_selection=1)

    def detect(self, image):
        """
        Detects the person in the image and returns a clean binary mask.
        The mask isolates the person (255 where person, 0 elsewhere).

        Args:
            image (np.ndarray): Input BGR image.

        Returns:
            tuple(mask, person_found):
                mask (np.ndarray): Binary mask (uint8) of same height/width as image.
                person_found (bool): True if a person is detected with sufficient confidence.
        """
        try:
            # -----------------------------------------------------------------
            # 1️⃣ Convert BGR → RGB for MediaPipe
            # -----------------------------------------------------------------
            image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

            # -----------------------------------------------------------------
            # 2️⃣ Run segmentation model
            # -----------------------------------------------------------------
            results = self.segmentation.process(image_rgb)
            if results.segmentation_mask is None:
                return None, False

            # -----------------------------------------------------------------
            # 3️⃣ Resize mask to match original image
            # -----------------------------------------------------------------
            mask = results.segmentation_mask
            mask = cv2.resize(mask, (image.shape[1], image.shape[0]))

            # -----------------------------------------------------------------
            # 4️⃣ Apply stricter threshold for crisp edges (default 0.5 → 0.7)
            # -----------------------------------------------------------------
            mask = (mask > 0.7).astype(np.uint8) * 255

            # -----------------------------------------------------------------
            # 5️⃣ Morphological cleanup (remove stray pixels and fill small gaps)
            # -----------------------------------------------------------------
            kernel = np.ones((5, 5), np.uint8)
            mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)  # fills small holes
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)   # removes small dots
            mask = cv2.medianBlur(mask, 5)  # smooths boundary edges

            # -----------------------------------------------------------------
            # 6️⃣ Person area validation — skip if too small
            # -----------------------------------------------------------------
            person_pixels = np.sum(mask > 0)
            total_pixels = mask.shape[0] * mask.shape[1]
            if person_pixels / total_pixels < 0.05:
                return None, False

            # -----------------------------------------------------------------
            # 7️⃣ Ensure type and shape consistency
            # -----------------------------------------------------------------
            if mask.dtype != np.uint8:
                mask = mask.astype(np.uint8)

            return mask, True

        except Exception as e:
            print(f"❌ Person detection error: {e}")
            return None, False
