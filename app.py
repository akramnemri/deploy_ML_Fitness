from flask import Flask, request, jsonify
from asgiref.wsgi import WsgiToAsgi
import joblib
import pandas as pd
import os
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# CRITICAL: Define ALL routes BEFORE creating the ASGI wrapper

@app.route("/")
def home():
    """Health check endpoint"""
    return {"message": "Fitness AI API is running!"}

# Load model with error handling
try:
    model_path = 'models/calories_gradient_boosting.pkl'
    if os.path.exists(model_path):
        calories_model = joblib.load(model_path)
        logger.info(f"Model loaded from {model_path}")
    else:
        logger.error(f"Model not found at {model_path}")
        calories_model = None
except Exception as e:
    logger.error(f"Error loading model: {e}")
    calories_model = None

@app.route("/predict", methods=["POST"])
def predict():
    if calories_model is None:
        return jsonify({"error": "Model not loaded"}), 500
    
    try:
        data = request.json
        df = pd.DataFrame([data])
        prediction = calories_model.predict(df)[0]
        return jsonify({"prediction": float(prediction)})
    except Exception as e:
        logger.error(f"Prediction error: {e}")
        return jsonify({"error": str(e)}), 400

# CRITICAL: Create wrapper AFTER all routes are defined
asgi_app = WsgiToAsgi(app)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(asgi_app, host="0.0.0.0", port=7860)