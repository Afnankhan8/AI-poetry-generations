const startSection = document.getElementById('start-section');
const instructionSection = document.getElementById('instruction-section');
const cameraSection = document.getElementById('camera-section');
const resultsSection = document.getElementById('results-section');
const startBtn = document.getElementById('start-btn');
const continueBtn = document.getElementById('continue-btn');
const backToStartBtn = document.getElementById('back-to-start-btn');
const backToInstructionBtn = document.getElementById('back-to-instruction-btn');
const homeBtn = document.getElementById('home-btn');
const newPoemBtn = document.getElementById('new-poem-btn');
const captureBtn = document.getElementById('capture-btn');
const printBtn = document.getElementById('print-btn');
const downloadBtn = document.getElementById('download-btn');
const changeLanguageBtn = document.getElementById('change-language-btn');
const statusEl = document.getElementById('status');
const loadingOverlay = document.getElementById('loading-overlay');

// Camera elements
const video = document.getElementById('video');
const canvas = document.getElementById('canvas');

// Results elements
const capturedImageEl = document.getElementById('captured-image');
const poemEl = document.getElementById('poem');
const currentDateEl = document.getElementById('current-date');
const emotionEl = document.getElementById('emotion');
const shirtColorEl = document.getElementById('shirt-color');
const hairColorEl = document.getElementById('hair-color');

// Language elements
const languageDisplay = document.getElementById('selected-language-display');
const resultLanguageDisplay = document.getElementById('result-language-display');
const poemTitleText = document.getElementById('poem-title-text');
const attributesTitle = document.getElementById('attributes-title');
const emotionLabel = document.getElementById('emotion-label');
const shirtColorLabel = document.getElementById('shirt-color-label');
const hairColorLabel = document.getElementById('hair-color-label');
const loadingTitle = document.getElementById('loading-title');
const loadingSubtitle = document.getElementById('loading-subtitle');

// Store current data
let currentImageData = null;
let currentPoemData = null;
let currentLanguage = 'english';

// Language translations
const translations = {
    english: {
        poemTitle: "The Poetic Lens",
        attributesTitle: "Detected Features",
        emotionLabel: "Emotion:",
        shirtColorLabel: "Shirt Color:",
        hairColorLabel: "Hair Color:",
        loadingTitle: "Creating Your Poem",
        loadingSubtitle: "Analyzing your image and generating poem...",
        step1: "Detecting face...",
        step2: "Analyzing features...",
        step3: "Generating poem..."
    },
    arabic: {
        poemTitle: "العدسة الشعرية",
        attributesTitle: "الميزات المكتشفة",
        emotionLabel: "المشاعر:",
        shirtColorLabel: "لون القميص:",
        hairColorLabel: "لون الشعر:",
        loadingTitle: "جاري إنشاء قصيدتك",
        loadingSubtitle: "جاري تحليل الصورة وإنشاء القصيدة...",
        step1: "جاري اكتشاف الوجه...",
        step2: "جاري تحليل الميزات...",
        step3: "جاري إنشاء القصيدة..."
    }
};

// === NAVIGATION ===
function showSection(section) {
    document.querySelectorAll('.section').forEach(s => {
        s.classList.remove('active');
    });
    section.classList.add('active');
    
    // Add entrance animation
    section.style.animation = 'none';
    setTimeout(() => {
        section.style.animation = 'fadeInUp 0.8s ease-out';
    }, 10);
}

// === LANGUAGE MANAGEMENT ===
function getSelectedLanguage() {
    const selectedLanguage = document.querySelector('input[name="language"]:checked');
    return selectedLanguage ? selectedLanguage.value : 'english';
}

function updateLanguageDisplay() {
    const language = getSelectedLanguage();
    currentLanguage = language;
    
    // Update displays
    const displayText = language === 'english' ? 'English' : 'العربية (Emirati Arabic)';
    languageDisplay.textContent = displayText;
    resultLanguageDisplay.textContent = displayText;
    
    // Update UI texts
    const langData = translations[language];
    poemTitleText.textContent = langData.poemTitle;
    attributesTitle.textContent = langData.attributesTitle;
    emotionLabel.textContent = langData.emotionLabel;
    shirtColorLabel.textContent = langData.shirtColorLabel;
    hairColorLabel.textContent = langData.hairColorLabel;
    loadingTitle.textContent = langData.loadingTitle;
    loadingSubtitle.textContent = langData.loadingSubtitle;
    
    // Update processing steps
    document.getElementById('step1').textContent = langData.step1;
    document.getElementById('step2').textContent = langData.step2;
    document.getElementById('step3').textContent = langData.step3;
}

function updatePoemContentForLanguage() {
    if (currentLanguage === 'arabic') {
        poemEl.classList.add('arabic');
    } else {
        poemEl.classList.remove('arabic');
    }
}

// Event Listeners
startBtn.addEventListener('click', () => {
    showSection(instructionSection);
});

continueBtn.addEventListener('click', () => {
    showSection(cameraSection);
    initCamera();
    updateLanguageDisplay();
});

backToStartBtn.addEventListener('click', () => {
    showSection(startSection);
});

backToInstructionBtn.addEventListener('click', () => {
    showSection(instructionSection);
    stopCamera();
});

changeLanguageBtn.addEventListener('click', () => {
    showSection(instructionSection);
    stopCamera();
});

homeBtn.addEventListener('click', () => {
    showSection(startSection);
    stopCamera();
});

newPoemBtn.addEventListener('click', () => {
    showSection(cameraSection);
    initCamera();
    updateLanguageDisplay();
});

// Language radio button change listeners
document.querySelectorAll('input[name="language"]').forEach(radio => {
    radio.addEventListener('change', updateLanguageDisplay);
});

// === WEBCAM FUNCTIONS ===
async function initCamera() {
    try {
        const stream = await navigator.mediaDevices.getUserMedia({
            video: { 
                width: { ideal: 1280 },
                height: { ideal: 720 },
                facingMode: "user"
            }
        });
        video.srcObject = stream;
        statusEl.textContent = "Camera ready! Position yourself in the frame and tap the camera button.";
        statusEl.style.color = "#00f5ff";
    } catch (err) {
        console.error("Camera error:", err);
        statusEl.textContent = "Camera access denied. Please allow camera permissions and refresh the page.";
        statusEl.style.color = "#ff6b6b";
        
        // Show demo image for testing
        setTimeout(() => {
            statusEl.innerHTML = "Camera not available. <br>Using demo mode for testing.";
            statusEl.style.color = "#ffa500";
        }, 2000);
    }
}

function stopCamera() {
    if (video.srcObject) {
        video.srcObject.getTracks().forEach(track => track.stop());
        video.srcObject = null;
    }
}

// === IMAGE CAPTURE ===
function captureImage() {
    const ctx = canvas.getContext('2d');
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    return canvas.toDataURL('image/jpeg', 0.8);
}

// === ANALYZE AND GENERATE POEM ===
async function analyzeAndGeneratePoem(imageData) {
    loadingOverlay.classList.add('active');
    statusEl.textContent = "Processing image and generating poem...";
    
    // Simulate processing steps
    const steps = document.querySelectorAll('.processing-steps .step');
    steps.forEach((step, index) => {
        setTimeout(() => {
            steps.forEach(s => s.classList.remove('active'));
            step.classList.add('active');
        }, index * 1000);
    });
    
    try {
        // Convert base64 to blob
        const response = await fetch(imageData);
        const blob = await response.blob();

        // Create FormData and send to backend
        const formData = new FormData();
        formData.append('image', blob, 'capture.jpg');
        formData.append('language', currentLanguage);

        const apiResponse = await fetch('/api/analyze', {
            method: 'POST',
            body: formData
        });

        if (!apiResponse.ok) {
            throw new Error(`Server error: ${apiResponse.status}`);
        }
        
        const data = await apiResponse.json();

        if (data.error) {
            throw new Error(data.error);
        }

        // Store and display results
        currentImageData = imageData;
        currentPoemData = data;
        showResults(data, imageData);
        statusEl.textContent = "Poem generated successfully!";
        statusEl.style.color = "#4CAF50";

    } catch (err) {
        console.error("Analysis error:", err);
        statusEl.textContent = "Error connecting to server. Using demo data...";
        statusEl.style.color = "#ffa500";
        
        // Fallback with demo data
        setTimeout(() => {
            const demoData = {
                attributes: {
                    emotion: getRandomEmotion(),
                    shirt_color: getRandomColor(),
                    hair_color: getRandomHairColor()
                },
                poem: generatePoem(currentLanguage)
            };
            
            currentImageData = imageData;
            currentPoemData = demoData;
            showResults(demoData, imageData);
            statusEl.textContent = "Demo poem generated successfully!";
            statusEl.style.color = "#4CAF50";
        }, 3000);
    } finally {
        setTimeout(() => {
            loadingOverlay.classList.remove('active');
        }, 3000);
    }
}

// === DISPLAY RESULTS ===
function showResults(data, imageData) {
    showSection(resultsSection);
    
    // Set current date
    const now = new Date();
    currentDateEl.textContent = now.toLocaleDateString('en-US', { 
        year: 'numeric', 
        month: 'long', 
        day: 'numeric' 
    });
    
    // Set captured image
    capturedImageEl.src = imageData;
    
    // Set attributes from backend
    if (data.attributes) {
        emotionEl.textContent = data.attributes.emotion || "Not detected";
        shirtColorEl.textContent = data.attributes.shirt_color || "Not detected";
        hairColorEl.textContent = data.attributes.hair_color || "Not detected";
    }
    
    // Update language display
    updateLanguageDisplay();
    updatePoemContentForLanguage();
    
    // Display poem with animation
    displayPoemWithAnimation(data.poem || "No poem generated");
}

// === POEM ANIMATION ===
function displayPoemWithAnimation(poem) {
    poemEl.innerHTML = "";
    const poemLines = poem.split("\n");
    
    let delay = 0;
    poemLines.forEach(line => {
        if (line.trim() === "") {
            const br = document.createElement("br");
            poemEl.appendChild(br);
            return;
        }
        
        const span = document.createElement("span");
        span.textContent = line;
        span.className = `poem-line ${currentLanguage === 'arabic' ? 'arabic' : ''}`;
        span.style.display = "block";
        span.style.maxWidth = "100%";
        span.style.wordWrap = "break-word";
        
        if (currentLanguage === 'arabic') {
            span.style.direction = "rtl";
            span.style.textAlign = "right";
        }
        
        setTimeout(() => {
            span.classList.add("visible");
        }, delay);
        
        poemEl.appendChild(span);
        delay += 300;
    });
}

// === PRINT CARD ===
printBtn.addEventListener('click', () => {
    if (!currentPoemData) {
        statusEl.textContent = "No poem data available";
        statusEl.style.color = "#ff6b6b";
        return;
    }
    
    try {
        window.print();
        statusEl.textContent = "Print dialog opened!";
        statusEl.style.color = "#4CAF50";
    } catch (err) {
        statusEl.textContent = "Error with print function";
        statusEl.style.color = "#ff6b6b";
    }
});

// === DOWNLOAD CARD ===
downloadBtn.addEventListener('click', () => {
    if (!currentPoemData) {
        statusEl.textContent = "No poem data available";
        statusEl.style.color = "#ff6b6b";
        return;
    }
    
    try {
        const poemText = currentPoemData.poem || "No poem content";
        const attributes = currentPoemData.attributes || {};
        const language = currentLanguage === 'english' ? 'English' : 'Arabic';
        
        const downloadText = `AI Poetry Booth - Your Poem Card\n\n` +
                           `Language: ${language}\n\n` +
                           `Poem For You:\n${poemText}\n\n` +
                           `Detected Features:\n` +
                           `Emotion: ${attributes.emotion || 'Not detected'}\n` +
                           `Shirt Color: ${attributes.shirt_color || 'Not detected'}\n` +
                           `Hair Color: ${attributes.hair_color || 'Not detected'}\n\n` +
                           `Generated on: ${new Date().toLocaleDateString()}\n` +
                           `AI Poetry Booth`;
        
        const blob = new Blob([downloadText], { type: 'text/plain' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `my-poem-card-${language.toLowerCase()}.txt`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
        
        statusEl.textContent = "Poem card downloaded successfully!";
        statusEl.style.color = "#4CAF50";
        
    } catch (err) {
        statusEl.textContent = "Error downloading poem card";
        statusEl.style.color = "#ff6b6b";
    }
});

// === CAPTURE BUTTON ===
captureBtn.addEventListener('click', () => {
    if (!video.srcObject) {
        // Demo mode - use placeholder
        statusEl.textContent = "Using demo mode...";
        const demoImageData = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='400' height='300' viewBox='0 0 400 300'%3E%3Crect width='400' height='300' fill='%23667eea'/%3E%3Ccircle cx='200' cy='150' r='80' fill='%23f0f0f0'/%3E%3Ccircle cx='180' cy='130' r='10' fill='%23333'/%3E%3Ccircle cx='220' cy='130' r='10' fill='%23333'/%3E%3Cpath d='M180 180 Q200 200 220 180' stroke='%23333' stroke-width='2' fill='none'/%3E%3C/svg%3E";
        analyzeAndGeneratePoem(demoImageData);
        return;
    }
    
    statusEl.textContent = "Capturing image...";
    const imageData = captureImage();
    analyzeAndGeneratePoem(imageData);
});

// === DEMO DATA (FALLBACK) ===
function getRandomEmotion() {
    const emotions = currentLanguage === 'english' 
        ? ['Happy 😊', 'Thoughtful 🤔', 'Calm 😌', 'Joyful 😄', 'Content 🥰', 'Excited 🤩']
        : ['سعيد 😊', 'مفكر 🤔', 'هادئ 😌', 'مبتهج 😄', 'راضي 🥰', 'متحمس 🤩'];
    return emotions[Math.floor(Math.random() * emotions.length)];
}

function getRandomColor() {
    const colors = currentLanguage === 'english'
        ? ['Blue 🔵', 'Black ⚫', 'White ⚪', 'Red 🔴', 'Green 🟢', 'Gray 🔘', 'Purple 🟣']
        : ['أزرق 🔵', 'أسود ⚫', 'أبيض ⚪', 'أحمر 🔴', 'أخضر 🟢', 'رمادي 🔘', 'بنفسجي 🟣'];
    return colors[Math.floor(Math.random() * colors.length)];
}

function getRandomHairColor() {
    const hairColors = currentLanguage === 'english'
        ? ['Brown 🟤', 'Black ⚫', 'Blonde 💛', 'Dark Brown', 'Red 🔴', 'Gray 🔘']
        : ['بني 🟤', 'أسود ⚫', 'أشقر 💛', 'بني غامق', 'أحمر 🔴', 'رمادي 🔘'];
    return hairColors[Math.floor(Math.random() * hairColors.length)];
}

function generatePoem(language) {
    if (language === 'arabic') {
        const arabicPoems = [
            "في هذه اللحظة المشرقة،\nروح فريدة، منظر جميل.\nبألوان صادقة وروح واضحة،\nذكرى نحتفظ بها باهتمام.\n\nلتكن رحلتك إلى الأمام،\nرائعة كما نرى.",
            
            "من خلال العدسة، قصة تروى،\nلحظات ثمينة، شجاعة وجريئة.\nوجودك هنا، نعمة خاصة،\nتنير هذا المكان.\n\nاستمر إلى الأمام، قوياً وصادقاً،\nالجوهر الجميل الذي هو أنت.",
            
            "صورة في تدفق الزمن العظيم،\nحيث تنمو بذور الإلهام.\nطاقتك، الهادئة والمشرقة،\nتملأ هذه اللحظة بنور نقي.\n\nلتكن كل خطوة تتخذها قدماً،\nمليئة بالفرح الذي ولدته هذه اللحظة."
        ];
        return arabicPoems[Math.floor(Math.random() * arabicPoems.length)];
    } else {
        const englishPoems = [
            "In this moment captured bright,\nA soul unique, a lovely sight.\nWith colors true and spirit clear,\nA memory we hold dear.\n\nMay your journey forward be,\nAs wonderful as what we see.",
            
            "Through the lens, a story told,\nOf moments precious, brave and bold.\nYour presence here, a special grace,\nThat lights up this very space.\n\nCarry forward, strong and true,\nThe beautiful essence that is you.",
            
            "A photograph in time's great flow,\nWhere seeds of inspiration grow.\nYour energy, both calm and bright,\nFills this moment with pure light.\n\nMay every step you take ahead,\nBe with the joy this moment bred."
        ];
        return englishPoems[Math.floor(Math.random() * englishPoems.length)];
    }
}

// === INITIALIZE ===
document.addEventListener('DOMContentLoaded', () => {
    showSection(startSection);
    updateLanguageDisplay();
    console.log("AI Poetry Booth ready for event!");
    
    // Add interactive effects
    document.querySelectorAll('.btn').forEach(btn => {
        btn.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-2px)';
        });
        btn.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0)';
        });
    });
    
    // Add ripple effect to buttons
    document.querySelectorAll('.btn').forEach(button => {
        button.addEventListener('click', function(e) {
            const ripple = document.createElement('span');
            const rect = this.getBoundingClientRect();
            const size = Math.max(rect.width, rect.height);
            const x = e.clientX - rect.left - size / 2;
            const y = e.clientY - rect.top - size / 2;
            
            ripple.style.width = ripple.style.height = size + 'px';
            ripple.style.left = x + 'px';
            ripple.style.top = y + 'px';
            ripple.classList.add('ripple');
            
            this.appendChild(ripple);
            
            setTimeout(() => {
                ripple.remove();
            }, 600);
        });
    });
    
    // Add CSS for ripple effect
    const style = document.createElement('style');
    style.textContent = `
        .ripple {
            position: absolute;
            border-radius: 50%;
            background-color: rgba(255, 255, 255, 0.7);
            transform: scale(0);
            animation: ripple 0.6s linear;
        }
        
        @keyframes ripple {
            to {
                transform: scale(4);
                opacity: 0;
            }
        }
    `;
    document.head.appendChild(style);
});