from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename
import os
import tensorflow as tf
from tensorflow.keras.preprocessing import image
import numpy as np
import base64

app = Flask(__name__, static_folder='frontend')
CORS(app)

# -----------------------------
# Configuration
# -----------------------------
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}
MODEL_PATH = "dr_model_finetuned.h5"

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# -----------------------------
# Load Model
# -----------------------------
model = tf.keras.models.load_model(MODEL_PATH, compile=False)
print("✅ Model loaded successfully!")

model_loaded = True

# -----------------------------
# Classes
# -----------------------------
CLASSES = ['No DR', 'Mild', 'Moderate', 'Severe', 'Proliferative DR']

# -----------------------------
# File Validation
# -----------------------------
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# -----------------------------
# Severity Info
# -----------------------------
def get_severity_info(severity_level):
    info = {
        0: {
            'level': 'No DR',
            'description': 'No signs of diabetic retinopathy detected.',
            'recommendation': 'Continue regular eye examinations and maintain good blood sugar control.',
            'risk': 'Low'
        },
        1: {
            'level': 'Mild',
            'description': 'Mild non-proliferative diabetic retinopathy detected.',
            'recommendation': 'Follow-up examination within 6-12 months.',
            'risk': 'Low-Medium'
        },
        2: {
            'level': 'Moderate',
            'description': 'Moderate non-proliferative diabetic retinopathy detected.',
            'recommendation': 'Consult an ophthalmologist within 3-6 months.',
            'risk': 'Medium'
        },
        3: {
            'level': 'Severe',
            'description': 'Severe diabetic retinopathy detected.',
            'recommendation': 'Immediate consultation with retinal specialist required.',
            'risk': 'High'
        },
        4: {
            'level': 'Proliferative DR',
            'description': 'Proliferative diabetic retinopathy detected.',
            'recommendation': 'Urgent treatment required to prevent vision loss.',
            'risk': 'Critical'
        }
    }
    return info.get(severity_level, info[0])

# -----------------------------
# Prediction Function
# -----------------------------
def predict_image(image_path):

    img = image.load_img(image_path, target_size=(224,224))
    img_array = image.img_to_array(img) / 255.0
    img_array = np.expand_dims(img_array, axis=0)

    preds = model.predict(img_array)

    class_index = np.argmax(preds)
    confidence = np.max(preds) * 100

    probabilities = {
        CLASSES[i]: round(float(preds[0][i] * 100), 2)
        for i in range(len(CLASSES))
    }

    return {
        'severity_value': int(class_index),
        'severity_class': CLASSES[class_index],
        'confidence': round(confidence,2),
        'probabilities': probabilities,
        'info': get_severity_info(class_index)
    }

# -----------------------------
# Routes
# -----------------------------
@app.route('/')
def index():
    return send_from_directory('frontend', 'index.html')

@app.route('/<path:path>')
def serve_static(path):
    return send_from_directory('frontend', path)

@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'healthy',
        'model_loaded': model_loaded
    })

@app.route('/api/predict', methods=['POST'])
def predict():

    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400

    file = request.files['file']

    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type'}), 400

    try:
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        result = predict_image(filepath)

        with open(filepath, "rb") as img_file:
            img_data = base64.b64encode(img_file.read()).decode("utf-8")

        result["image_data"] = f"data:image/jpeg;base64,{img_data}"

        os.remove(filepath)

        return jsonify(result)

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/classes', methods=['GET'])
def get_classes():
    return jsonify({
        'classes': CLASSES,
        'info': [get_severity_info(i) for i in range(len(CLASSES))]
    })

# -----------------------------
# Run Server
# -----------------------------
if __name__ == '__main__':

    print("="*50)
    print("Diabetic Retinopathy Detection System")
    print("="*50)
    print(f"Model Path: {MODEL_PATH}")
    print(f"Model Loaded: {model_loaded}")
    print("="*50)

    port = int(os.environ.get('PORT', 5000))
    app.run(debug=True, host='0.0.0.0', port=port)