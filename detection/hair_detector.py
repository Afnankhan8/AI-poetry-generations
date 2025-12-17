import cv2
import numpy as np
from sklearn.cluster import KMeans
import logging

logger = logging.getLogger(__name__)

class HairDetector:
    """
    Detects the dominant hair color from the image using a person mask.
    Uses k-means clustering for robust color finding.
    """
    
    def __init__(self):
        # A set of 'standard' hair color labels for the poetry generator
        self.color_map = {
            # BGR colors mapped to labels
            (30, 30, 30): "black",
            (50, 50, 80): "dark brown",
            (100, 100, 150): "light brown",
            (150, 180, 200): "blonde",
            (180, 200, 210): "platinum blonde",
            (0, 100, 180): "auburn", # Reddish/Brown
            (50, 50, 150): "chestnut",
            (200, 0, 100): "colored (red)",
            (100, 50, 150): "colored (purple)",
            (10, 150, 150): "colored (blue)",
            (150, 150, 10): "colored (green)",
        }

    def _get_dominant_color(self, roi):
        """Find the dominant color in the ROI using k-means clustering."""
        if roi is None or roi.size == 0:
            return None

        # Reshape the image to be a list of pixels
        pixels = roi.reshape((-1, 3))
        # Convert to float for k-means
        pixels = np.float32(pixels)

        # Use 3 clusters to find dominant colors (hair, background, highlight)
        n_clusters = 3
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 100, 0.2)
        _, labels, centers = cv2.kmeans(pixels, n_clusters, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS)
        
        # Find the most common cluster (dominant color)
        # Note: We assume the largest cluster is the hair color
        hist, _ = np.histogram(labels, bins=np.arange(n_clusters + 1))
        dominant_color = centers[np.argmax(hist)]
        
        return dominant_color.astype(int)

    def _match_color_to_label(self, dominant_bgr):
        """Match the dominant BGR color to a predefined label."""
        if dominant_bgr is None:
            return "unknown"
            
        # Function to calculate Euclidean distance between two colors
        def dist(c1, c2):
            return np.sqrt(np.sum((np.array(c1) - np.array(c2))**2))

        min_dist = float('inf')
        best_label = "unknown"
        
        # Iterate through the predefined color map
        for bgr, label in self.color_map.items():
            d = dist(dominant_bgr, bgr)
            if d < min_dist:
                min_dist = d
                best_label = label
                
        # If the minimum distance is still very high, it might be a truly unique or misidentified color
        if min_dist > 150: # Threshold for 'unique' color
            return f"unique color (closest to {best_label})"
            
        return best_label

    def detect_hair_color(self, image_bgr, person_mask):
        """
        Detects the hair color. It assumes the hair is near the top of the person.
        """
        try:
            h, w = image_bgr.shape[:2]
            
            # Use the top third of the person mask as the Hair ROI
            # This is a simplification; a dedicated hair segmentation model would be better.
            hair_roi_mask = np.zeros_like(person_mask)
            
            # Find the top y coordinate of the person
            coords = np.where(person_mask > 0)
            if not coords[0].size:
                return "unknown"
                
            y_min_person = coords[0].min()
            y_max_person = coords[0].max()
            
            # Define the 'hair' area as the top 30% of the detected person
            hair_height = int((y_max_person - y_min_person) * 0.3)
            y_max_hair_area = y_min_person + hair_height
            
            # Apply the person mask only to the top area
            hair_roi_mask[y_min_person:y_max_hair_area, :] = person_mask[y_min_person:y_max_hair_area, :]
            
            # Extract pixels within the hair ROI mask
            hair_pixels = image_bgr[hair_roi_mask > 0]
            
            if hair_pixels.size == 0:
                logger.debug("No hair pixels found in ROI.")
                return "unknown"

            dominant_bgr = self._get_dominant_color(hair_pixels)
            
            hair_label = self._match_color_to_label(dominant_bgr)
            
            return hair_label
            
        except Exception as e:
            logger.exception("Hair color detection failed.")
            return "unknown"