from flask import Flask, request, jsonify, render_template
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing import image
import numpy as np
import pandas as pd
import os
import joblib
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Create uploads folder if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# ===== Load Models =====
CLASSIFICATION_MODEL_PATH = "models/lung_cancer_model.h5"
SURVIVAL_MODEL_PATH = "models/survival_model.joblib"

try:
    classification_model = load_model(CLASSIFICATION_MODEL_PATH)
    print(" Classification model loaded successfully")
except Exception as e:
    print(f" Error loading classification model: {e}")
    classification_model = None

try:
    survival_data = joblib.load(SURVIVAL_MODEL_PATH)
    print("✅ Survival model loaded successfully")
    
    # Extract components from the saved dictionary
    if isinstance(survival_data, dict):
        survival_model = survival_data.get('model')
        label_encoder = survival_data.get('label_encoder')
        feature_names = survival_data.get('feature_names')
        model_type = survival_data.get('model_type', 'unknown')
        print(f"   Model type: {model_type}")
        print(f"   Features: {len(feature_names)} features")
    else:
        survival_model = survival_data
        label_encoder = None
        feature_names = None
        model_type = 'unknown'
    
except Exception as e:
    print(f" Error loading survival model: {e}")
    survival_model = None
    label_encoder = None
    feature_names = None

# ===== Class labels for classification =====
class_names = ['Lung Adenocarcinoma (ACA)', 'Normal Lung', 'Lung Squamous Cell Carcinoma (SCC)']

# ===== Helper Functions =====
def preprocess_image(img_path):
    """Preprocess image for classification model"""
    img = image.load_img(img_path, target_size=(128, 128))
    img_array = image.img_to_array(img)
    img_array = np.expand_dims(img_array, axis=0)
    img_array = img_array / 255.0
    return img_array

def predict_survival(patient_data):
    """Predict survival rate based on patient data"""
    if survival_model is None:
        return {"error": "Survival model not loaded"}
    
    # Define feature order (must match training)
    features = [
        'Age', 'Gender', 'Air Pollution', 'Alcohol use', 'Dust Allergy',
        'OccuPational Hazards', 'Genetic Risk', 'chronic Lung Disease',
        'Balanced Diet', 'Obesity', 'Smoking', 'Passive Smoker',
        'Chest Pain', 'Coughing of Blood', 'Fatigue', 'Weight Loss',
        'Shortness of Breath', 'Wheezing', 'Swallowing Difficulty',
        'Clubbing of Finger Nails', 'Frequent Cold', 'Dry Cough', 'Snoring'
    ]
    
    # Use saved feature names if available, otherwise use default
    if feature_names is not None:
        features = feature_names
    
    try:
        # Create DataFrame with proper column names (Pipeline expects DataFrame)
        import pandas as pd
        X = pd.DataFrame([[patient_data.get(f, 0) for f in features]], columns=features)
        
        # Make prediction
        prediction = survival_model.predict(X)
        
        # Get probabilities if available
        probability = None
        if hasattr(survival_model, 'predict_proba'):
            probability = survival_model.predict_proba(X)
        
        # Decode prediction using label encoder
        if label_encoder is not None:
            predicted_label = label_encoder.inverse_transform(prediction)[0]
            
            # Map to risk levels
            if 'high' in predicted_label.lower():
                risk_level = 1
                survival_prediction = 'High Risk'
            elif 'medium' in predicted_label.lower() or 'med' in predicted_label.lower():
                risk_level = 0
                survival_prediction = 'Medium Risk'
            else:
                risk_level = 0
                survival_prediction = 'Low Risk'
        else:
            # Fallback if no encoder
            risk_level = int(prediction[0])
            survival_prediction = 'High Risk' if risk_level == 1 else 'Low Risk'
        
        result = {
            'survival_prediction': survival_prediction,
            'risk_level': risk_level
        }
        
        if probability is not None:
            result['confidence'] = float(np.max(probability[0]) * 100)
            
            # Add all class probabilities if encoder available
            if label_encoder is not None:
                result['all_probabilities'] = {
                    label_encoder.classes_[i]: float(probability[0][i] * 100)
                    for i in range(len(label_encoder.classes_))
                }
        
        return result
        
    except Exception as e:
        return {"error": f"Prediction error: {str(e)}"}

# ===== Routes =====
@app.route('/')
def home():
    """Main landing page"""
    return render_template('index.html')

@app.route('/classification')
def classification_page():
    """Classification page"""
    return render_template('classification.html')

@app.route('/survival')
def survival_page():
    """Survival prediction page"""
    return render_template('survival.html')

@app.route('/api/classify', methods=['POST'])
def classify():
    """API endpoint for lung cancer classification"""
    if classification_model is None:
        return jsonify({"error": "Classification model not loaded"}), 500
    
    if 'file' not in request.files:
        return jsonify({"error": "No file provided"}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No file selected"}), 400
    
    if not file.filename.lower().endswith(('.png', '.jpg', '.jpeg')):
        return jsonify({"error": "Invalid file type. Please upload a PNG or JPEG image"}), 400
    
    try:
        # Save file temporarily
        filename = secure_filename(file.filename)
        temp_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(temp_path)
        
        # Preprocess and predict
        img_array = preprocess_image(temp_path)
        predictions = classification_model.predict(img_array)
        predicted_class_idx = np.argmax(predictions)
        predicted_class = class_names[predicted_class_idx]
        confidence = float(np.max(predictions) * 100)
        
        # Get all class probabilities
        all_predictions = {
            class_names[i]: float(predictions[0][i] * 100) 
            for i in range(len(class_names))
        }
        
        # Clean up
        os.remove(temp_path)
        
        return jsonify({
            "success": True,
            "predicted_class": predicted_class,
            "confidence": round(confidence, 2),
            "all_predictions": all_predictions
        })
    
    except Exception as e:
        # Clean up on error
        if os.path.exists(temp_path):
            os.remove(temp_path)
        return jsonify({"error": str(e)}), 500

@app.route('/api/predict-survival', methods=['POST'])
def predict_survival_api():
    """API endpoint for survival prediction"""
    if survival_model is None:
        return jsonify({"error": "Survival model not loaded"}), 500
    
    try:
        patient_data = request.json
        
        # Validate required fields
        required_fields = ['Age', 'Gender']
        for field in required_fields:
            if field not in patient_data:
                return jsonify({"error": f"Missing required field: {field}"}), 400
        
        result = predict_survival(patient_data)
        
        if "error" in result:
            return jsonify(result), 500
        
        return jsonify({
            "success": True,
            **result
        })
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    print("Flask server starting...")
    print("Classification model:", " Loaded" if classification_model else " Not loaded")
    print("Survival model:", "Loaded" if survival_model else "Not loaded")
    print("Server running on http://127.0.0.1:5000/")
    app.run(debug=True, host="127.0.0.1", port=5000)