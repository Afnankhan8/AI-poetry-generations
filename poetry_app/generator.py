import os
import random
import logging
import google.generativeai as genai
from dotenv import load_dotenv
import tensorflow as tf

# ----------------------------- CONFIG -----------------------------
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

# TFLite Interpreter optional setup
try:
    Interpreter = tf.lite.Interpreter
except AttributeError:
    Interpreter = None
    logging.warning("TFLite Interpreter unavailable. Local TF model disabled.")

# Load environment variables
load_dotenv()
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    logging.warning("⚠️ GEMINI_API_KEY not found. Poetry generation may fail.")

# ------------------------- POETRY GENERATOR ------------------------
class PoetryGenerator:
    """
    Generates short, uplifting poetry using Gemini 2.5 Flash.
    Inputs: detected emotion, shirt color, hair color, language preference.
    """
    def __init__(self, api_key=GEMINI_API_KEY, model='gemini-2.5-flash'):
        if not api_key:
            raise ValueError("❌ GEMINI_API_KEY not found. Set it in .env or environment.")
        
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(model)
        self.styles = [
            "warm and uplifting",
            "bright and motivating",
            "serene and inspiring",
            "cheerful and positive",
            "calm and encouraging"
        ]

    def generate(self, emotion, shirt_color, hair_color, language='english', user_name=None, time_of_day=None):
        """
        Generate short declarative poem based on detected attributes in selected language.
        """
        try:
            style = random.choice(self.styles)

            # -------------------- BUILD PROMPT BASED ON LANGUAGE --------------------
            if language.lower() == 'arabic':
                prompt = self._build_arabic_prompt(emotion, shirt_color, hair_color, user_name, time_of_day, style)
            else:
                prompt = self._build_english_prompt(emotion, shirt_color, hair_color, user_name, time_of_day, style)

            # -------------------- CALL GEMINI API --------------------
            response = self.model.generate_content(prompt)
            poem = getattr(response, "text", "").strip()
            poem = self._clean_poem(poem)

            # Safety check
            if not poem:
                raise Exception("Empty response from Gemini API.")
            
            return poem

        except Exception as e:
            logging.error(f"⚠️ Poetry generation failed: {e}")
            return self._fallback_poem(emotion, shirt_color, hair_color, language, user_name)

    def _build_english_prompt(self, emotion, shirt_color, hair_color, user_name, time_of_day, style):
        """Build prompt for English poetry generation"""
        prompt = f"""
You are an empathetic AI poet.
Create a very short (3–5 lines), positive, uplifting, and declarative poem
based on the following observed features:

- Emotion: {emotion}
- Shirt color: {shirt_color}
- Hair color: {hair_color}
"""
        if user_name:
            prompt += f"- User name: {user_name}\n"
        if time_of_day:
            prompt += f"- Time of day: {time_of_day}\n"

        prompt += f"""
Instructions:
1. Use declarative statements only (no questions).
2. Make the poem visually descriptive using colors and emotions.
3. Be motivational, positive, and simple to understand.
4. Keep it short and engaging for the reader.
5. Focus on the reader's strengths and qualities.
6. Write in modern, natural English.

Now write the poem in a {style} style:
"""
        return prompt

    def _build_arabic_prompt(self, emotion, shirt_color, hair_color, user_name, time_of_day, style):
        """Build prompt for Emirati Arabic poetry generation"""
        
        # Translate emotions to Arabic for context
        emotion_ar = self._translate_emotion_to_arabic(emotion)
        
        prompt = f"""
أنت شاعر إماراتي ماهر.
اكتب قصيدة قصيرة جداً (3-5 أسطر)، إيجابية، محفزة، وتصريحية
بناءً على الصفات التالية:

- المشاعر: {emotion} ({emotion_ar})
- لون القميص: {shirt_color}
- لون الشعر: {hair_color}
"""
        if user_name:
            prompt += f"- اسم المستخدم: {user_name}\n"
        if time_of_day:
            prompt += f"- وقت اليوم: {time_of_day}\n"

        prompt += f"""
التعليمات:
1. استخدم جمل تصريحية فقط (بدون أسئلة).
2. اجعل القصيدة تصف الألوان والمشاعر بشكل بصري.
3. كن محفزاً، إيجابياً، وسهل الفهم.
4. حافظ على القصيدة قصيرة وجذابة للقارئ.
5. ركز على نقاط قوة القراء وصفاتهم.
6. اكتب باللهجة الإماراتية العربية المعاصرة (ليس الفصحى الكلاسيكية).
7. استخدم لغة طبيعية ومحكية تناسب الشخص العادي.
8. تأكد من أن القصيدة تعكس الثقافة الإماراتية برقي.

الآن اكتب القصيدة بأسلوب {style}:
"""
        return prompt

    def _translate_emotion_to_arabic(self, emotion):
        """Translate common emotions to Arabic for context"""
        emotion_translations = {
            'happy': 'سعيد',
            'joyful': 'مبتهج',
            'sad': 'حزين',
            'angry': 'غاضب',
            'surprised': 'مندهش',
            'fearful': 'خائف',
            'disgusted': 'مشمئز',
            'neutral': 'محايد',
            'tired': 'متعب',
            'excited': 'متحمس',
            'calm': 'هادئ',
            'confused': 'مرتبك'
        }
        return emotion_translations.get(emotion.lower(), emotion)

    def _clean_poem(self, poem: str) -> str:
        """Remove markdown or unnecessary symbols and empty lines"""
        poem = poem.replace("*", "").replace("#", "").replace("_", "")
        lines = [line.strip() for line in poem.split("\n") if line.strip()]
        return "\n".join(lines)

    def _fallback_poem(self, emotion, shirt_color, hair_color, language='english', user_name=None):
        """Generate simple, positive, short poem if Gemini API fails"""
        if language.lower() == 'arabic':
            return self._fallback_arabic_poem(emotion, shirt_color, hair_color, user_name)
        else:
            return self._fallback_english_poem(emotion, shirt_color, hair_color, user_name)

    def _fallback_english_poem(self, emotion, shirt_color, hair_color, user_name=None):
        """Fallback English poem"""
        greeting = f"{user_name}, " if user_name else ""
        return (
            f"{greeting}your {hair_color} hair shines with {shirt_color} light,\n"
            f"Your {emotion} spirit spreads warmth and delight.\n"
            f"Step forward, embrace the day,\n"
            f"Positive energy lights your way."
        )

    def _fallback_arabic_poem(self, emotion, shirt_color, hair_color, user_name=None):
        """Fallback Emirati Arabic poem"""
        emotion_ar = self._translate_emotion_to_arabic(emotion)
        greeting = f"{user_name}، " if user_name else ""
        return (
            f"{greeting}شعرك {hair_color} يلمع بنور {shirt_color}\n"
            f"روحك {emotion_ar} تنشر الدفء والبهجة\n"
            f"تقدّم بثقة، احتضن اليوم\n"
            f"الطاقة الإيجابية تنير طريقك"
        )


# ----------------------- SELF-TEST -----------------------
if __name__ == "__main__":
    try:
        generator = PoetryGenerator()

        # Test case 1 - English
        poem1 = generator.generate("joyful", "yellow", "black", language="english", user_name="Afnan", time_of_day="morning")
        print("\n--- English Poem 1 ---\n", poem1)

        # Test case 2 - Arabic
        poem2 = generator.generate("tired", "blue", "brown", language="arabic", user_name="خالد", time_of_day="evening")
        print("\n--- Arabic Poem 2 ---\n", poem2)

        # Test case 3 - English
        poem3 = generator.generate("calm", "white", "blonde", language="english")
        print("\n--- English Poem 3 ---\n", poem3)

    except Exception as e:
        print(f"Error during self-test: {e}")