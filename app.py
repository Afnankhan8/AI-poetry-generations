from flask import Flask, request, jsonify, send_from_directory, render_template
from flask_cors import CORS
import os
import cv2
import numpy as np
from datetime import datetime
from detection.person_detector import PersonDetector
from detection.emotion_detector import EmotionDetector
from detection.hair_detector import HairDetector
from poetry_app.generator import PoetryGenerator
from dotenv import load_dotenv
from detection.professional_color_detector import ProfessionalColorDetector

# ---------------------------------------------------------------------
# Load environment variables (like GEMINI_API_KEY)
# ---------------------------------------------------------------------
load_dotenv()

app = Flask(__name__)
CORS(app)

# ---------------------------------------------------------------------
# Environment & Folder Setup
# ---------------------------------------------------------------------
UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

api_key = os.getenv('GEMINI_API_KEY')
if not api_key:
    print("⚠️ WARNING: GEMINI_API_KEY is not set. API-dependent features may fail.")
    
# Path to your Google Cloud Vision key
GOOGLE_API_KEY_PATH = r"C:\Users\Afnan khan\Desktop\poetry\deep-mechanism-468707-h3-9d9fca20d57f.json"

# ---------------------------------------------------------------------
# Initialize AI Modules
# ---------------------------------------------------------------------
person_detector = PersonDetector()
color_detector = ProfessionalColorDetector()
hair_detector = HairDetector()
emotion_detector = EmotionDetector(api_key=api_key)
poetry_generator = PoetryGenerator(api_key=api_key)

# ---------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------

@app.route('/')
def home():
    """Serve homepage"""
    return render_template('index.html')

@app.route('/api/analyze', methods=['POST'])
def analyze_image():
    """
    Main API endpoint:
    1. Detect person
    2. Extract features (color, emotion, hair)
    3. Generate poetry in selected language
    """
    try:
        # -----------------------------------------------------------------
        # 1️⃣ Validate and Save Uploaded Image
        # -----------------------------------------------------------------
        if 'image' not in request.files:
            return jsonify({'error': 'No image provided'}), 400

        file = request.files['image']
        
        # Get language preference (default to English)
        language = request.form.get('language', 'english').lower()
        if language not in ['english', 'arabic']:
            language = 'english'
            
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'capture_{timestamp}.jpg'
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        file.save(filepath)

        image = cv2.imread(filepath)
        if image is None:
            return jsonify({'error': 'Invalid or unreadable image file'}), 400

        # -----------------------------------------------------------------
        # 2️⃣ Detect Person (Background Removed)
        # -----------------------------------------------------------------
        person_mask, person_found = person_detector.detect(image)
        if not person_found or person_mask is None:
            return jsonify({'error': 'No person detected in the image'}), 400

        # --- Ensure mask matches image shape and type ---
        if person_mask.shape[:2] != image.shape[:2]:
            person_mask = cv2.resize(person_mask, (image.shape[1], image.shape[0]))
        if person_mask.dtype != np.uint8:
            person_mask = person_mask.astype(np.uint8)

        # --- Create person-only visualization ---
        masked_image = cv2.bitwise_and(image, image, mask=person_mask)
        masked_filename = f'masked_{timestamp}.png'
        masked_filepath = os.path.join(UPLOAD_FOLDER, masked_filename)

        # Save transparent PNG (person only)
        b, g, r = cv2.split(image)
        rgba = cv2.merge((b, g, r, person_mask))
        cv2.imwrite(masked_filepath, rgba)

        # -----------------------------------------------------------------
        # 3️⃣ Detect Attributes
        # -----------------------------------------------------------------
        shirt_color = color_detector.get_shirt_color(image, mask=person_mask)
        emotion = emotion_detector.detect_emotion(image)
        hair_color = hair_detector.detect_hair_color(image, person_mask)

        # -----------------------------------------------------------------
        # 4️⃣ Generate Poetry (Based on Visual Features and Language)
        # -----------------------------------------------------------------
        poem = poetry_generator.generate(
            emotion=emotion,
            shirt_color=shirt_color,
            hair_color=hair_color,
            language=language
        )

        # -----------------------------------------------------------------
        # 5️⃣ Return JSON Response
        # -----------------------------------------------------------------
        return jsonify({
            'success': True,
            'image_url': f'/uploads/{filename}',
            'masked_image_url': f'/uploads/{masked_filename}',  # Person-only PNG
            'attributes': {
                'emotion': emotion,
                'shirt_color': shirt_color,
                'hair_color': hair_color,
                'language': language
            },
            'poem': poem
        })

    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return jsonify({
            'error': f'An unexpected error occurred: {str(e)}'
        }), 500

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    """Serve uploaded or processed images"""
    return send_from_directory(UPLOAD_FOLDER, filename)

@app.route('/health')
def health():
    """Health check"""
    return jsonify({'status': 'healthy'})

# ---------------------------------------------------------------------
# App Entry Point
# ---------------------------------------------------------------------
if __name__ == '__main__':
    # Run Flask on all interfaces
    app.run(debug=True, host='0.0.0.0', port=5000)