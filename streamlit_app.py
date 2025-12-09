"""
streamlit_app.py
A robust Streamlit front-end for your calories Gradient Boosting model.

Features:
- Looks for model in common paths under /models and project root.
- Allows uploading a model file at runtime if not present.
- Single-item form and CSV batch upload support.
- Reproduces the same cleaning/preprocessing steps used in training.
- Returns predictions and allows CSV download of batch predictions.

Run locally:
pip install -r requirements.txt
streamlit run streamlit_app.py
"""

import streamlit as st
import pandas as pd
import numpy as np
import joblib
import os
import io
import tempfile
from typing import List

st.set_page_config(page_title="Calories Prediction Demo", layout="centered")

st.title("Calories Prediction — Streamlit Demo")
st.markdown(
    """
This demo uses your Gradient Boosting pipeline (the same preprocessing + model)
to predict calories burned. The app will try to find a model file in common paths.
You can also upload a model (.pkl / .joblib) at runtime.
"""
)

# --- CONFIG: expected feature columns (from your training script)
TRAIN_FEATURE_COLS = [
    "Age",
    "Weight (kg)",
    "Height (m)",
    "Avg_BPM",
    "Resting_BPM",
    "Session_Duration (hours)",
    "Fat_Percentage",
    "Workout_Frequency (days/week)",
    "Experience_Level",
    "BMI",
    "Workout_Type",
]

# Candidate model paths to auto-detect
MODEL_CANDIDATES = [
    os.path.join("models", "calories_model_gradient_boosting.pkl"),
    os.path.join("models", "calories_model.pkl"),
    os.path.join("models", "calories_model_gradient_boosting.joblib"),
    "calories_model_gradient_boosting.pkl",
    "calories_model_gradient_boosting.joblib",
    "calories_model.pkl",
]

# ---------- Utilities ----------
def find_model_path() -> str:
    """Return the first existing model path or empty string."""
    for p in MODEL_CANDIDATES:
        if os.path.exists(p):
            return p
    return ""

@st.cache_resource
def load_model_from_path(path: str):
    """Load a joblib model from path (cached)."""
    try:
        model = joblib.load(path)
        return model
    except Exception as e:
        st.error(f"Failed loading model from {path}: {e}")
        return None

def load_model_from_upload(uploaded_file) -> object:
    """Save uploaded file to temp file and joblib.load it."""
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pkl") as tmp:
            tmp.write(uploaded_file.getbuffer())
            tmp.flush()
            tmp_path = tmp.name
        model = joblib.load(tmp_path)
        return model
    except Exception as e:
        st.error(f"Failed to load uploaded model: {e}")
        return None

def sanitize_and_prepare(df: pd.DataFrame) -> pd.DataFrame:
    """
    Apply the same cleaning logic that the training script used:
    - Remove tab characters and whitespace on numeric columns
    - Convert numeric columns to numeric types
    - Clean Workout_Type strings
    - Compute BMI if missing (Height in meters)
    - Reorder columns to TRAIN_FEATURE_COLS
    """
    df = df.copy()

    # Normalize column names (strip)
    df.columns = [c.strip() for c in df.columns]

    # Replace common alternative column names
    alt_names = {
        "Weight_kg": "Weight (kg)",
        "Weight (kgs)": "Weight (kg)",
        "Height_cm": "Height (m)",
        "Height (cm)": "Height (m)",  # user may provide cm — convert later
    }
    for alt, std in alt_names.items():
        if alt in df.columns and std not in df.columns:
            df[std] = df[alt]

    # If user provided Height in cm, convert to meters
    if "Height (cm)" in df.columns and "Height (m)" not in df.columns:
        df["Height (m)"] = pd.to_numeric(df["Height (cm)"], errors="coerce") / 100.0

    # Replace tabs and whitespace in string columns, then coerce numerics
    possible_numeric_cols = [
        "Age",
        "Weight (kg)",
        "Height (m)",
        "Avg_BPM",
        "Resting_BPM",
        "Session_Duration (hours)",
        "Fat_Percentage",
        "Workout_Frequency (days/week)",
        "Experience_Level",
        "BMI",
    ]
    for col in possible_numeric_cols:
        if col in df.columns:
            # remove literal tab characters and whitespace
            df[col] = (
                df[col]
                .astype(str)
                .str.replace(r"\t", "", regex=True)
                .str.replace(r"\n", "", regex=True)
                .str.strip()
            )
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # Clean Workout_Type
    if "Workout_Type" in df.columns:
        df["Workout_Type"] = (
            df["Workout_Type"]
            .astype(str)
            .str.replace(r"\t|\n|\r", "", regex=True)
            .str.strip()
        )
        df["Workout_Type"].replace(["nan", ""], np.nan, inplace=True)

    # Compute BMI if missing and we have weight & height
    if "BMI" not in df.columns or df["BMI"].isna().any():
        if ("Weight (kg)" in df.columns) and ("Height (m)" in df.columns):
            # Calculate BMI safely
            def safe_bmi(row):
                try:
                    w = float(row.get("Weight (kg)", np.nan))
                    h = float(row.get("Height (m)", np.nan))
                    if pd.isna(w) or pd.isna(h) or h == 0:
                        return np.nan
                    return w / (h * h)
                except Exception:
                    return np.nan

            df["BMI"] = df.apply(safe_bmi, axis=1)

    # At this stage, ensure TRAIN_FEATURE_COLS exist
    missing = [c for c in TRAIN_FEATURE_COLS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns for model: {missing}")

    # Reorder and return only the needed columns
    df = df[TRAIN_FEATURE_COLS]
    # final NaN check
    if df[TRAIN_FEATURE_COLS].isna().any().any():
        raise ValueError("NaN values present in numeric features after cleaning.")
    return df

def predict_df(model, df: pd.DataFrame) -> List[float]:
    """Return predictions list for the dataframe using provided model."""
    preds = model.predict(df)
    # If numpy scalar or array, convert to list
    return np.array(preds).tolist()

# ---------- UI: Model loader ----------
st.sidebar.header("Model / Deployment")
model_path_detected = find_model_path()
model = None

if model_path_detected:
    st.sidebar.success(f"Found model: {model_path_detected}")
    model = load_model_from_path(model_path_detected)
else:
    st.sidebar.warning("No model detected in default locations.")

uploaded_model = st.sidebar.file_uploader("Upload model (.pkl/.joblib) — optional", type=["pkl", "joblib"])
if uploaded_model is not None:
    st.sidebar.info("Loading uploaded model...")
    model = load_model_from_upload(uploaded_model)
    if model is not None:
        st.sidebar.success("Model loaded from upload.")

if model is None:
    st.info("No model loaded yet. Upload a model or place it under /models and reload.")
    st.stop()  # stop app until a model is present

st.sidebar.markdown("---")
st.sidebar.write("Model type: " + type(model).__name__)

# ---------- UI: Choose mode ----------
mode = st.radio("Mode", ["Single input (form)", "Batch upload (CSV)"], index=0)

if mode == "Single input (form)":
    st.subheader("Single sample input")
    with st.form("single_form"):
        Age = st.number_input("Age", min_value=10, max_value=120, value=30)
        Weight = st.number_input("Weight (kg)", min_value=30.0, max_value=300.0, value=75.0)
        # Height input: allow cm or meters
        height_input = st.number_input("Height (cm) — enter in cm or use meters later", value=175.0)
        if height_input > 10:  # assume cm if > 10
            Height_m = height_input / 100.0
        else:
            Height_m = height_input
        Avg_BPM = st.number_input("Avg BPM", min_value=30, max_value=220, value=130)
        Resting_BPM = st.number_input("Resting BPM", min_value=30, max_value=150, value=70)
        Session_Duration = st.number_input("Session Duration (hours)", min_value=0.1, max_value=10.0, value=1.0, step=0.1)
        Fat_Percentage = st.number_input("Fat Percentage", min_value=1.0, max_value=70.0, value=20.0, step=0.1)
        Workout_Frequency = st.number_input("Workout Frequency (days/week)", min_value=0, max_value=14, value=3)
        Experience_Level = st.number_input("Experience Level (1=Beginner, 2=Intermediate, 3=Advanced)", min_value=1, max_value=10, value=2)
        BMI_input = st.number_input("BMI (optional) — leave 0 to auto-calc", value=0.0, step=0.1)
        Workout_Type = st.text_input("Workout Type (e.g., Running, HIIT, Strength)", value="Running")
        submitted = st.form_submit_button("Predict")

    if submitted:
        # Build DataFrame consistent with TRAIN_FEATURE_COLS
        sample = {
            "Age": Age,
            "Weight (kg)": Weight,
            "Height (m)": Height_m,
            "Avg_BPM": Avg_BPM,
            "Resting_BPM": Resting_BPM,
            "Session_Duration (hours)": Session_Duration,
            "Fat_Percentage": Fat_Percentage,
            "Workout_Frequency (days/week)": Workout_Frequency,
            "Experience_Level": Experience_Level,
            "BMI": BMI_input if BMI_input > 0 else np.nan,
            "Workout_Type": Workout_Type,
        }
        df_sample = pd.DataFrame([sample])
        try:
            df_clean = sanitize_and_prepare(df_sample)
            preds = predict_df(model, df_clean)
            st.success(f"Predicted calories burned: {preds[0]:.2f}")
            # Show raw model output if available
            st.write("Input (after cleaning):")
            st.dataframe(df_clean.T)
        except Exception as e:
            st.error(f"Prediction failed: {e}")

else:
    st.subheader("Batch CSV upload")
    st.markdown(
        """
        Upload a CSV file with columns matching these names (case sensitive):\n\n
        **Age, Weight (kg), Height (m) OR Height (cm), Avg_BPM, Resting_BPM, Session_Duration (hours), Fat_Percentage, Workout_Frequency (days/week), Experience_Level, BMI (optional), Workout_Type**
        """
    )
    csv_file = st.file_uploader("Upload CSV", type=["csv"])
    if csv_file is not None:
        try:
            df_raw = pd.read_csv(csv_file)
        except Exception as e:
            st.error(f"Could not read CSV: {e}")
            st.stop()

        st.write("Preview of uploaded CSV:")
        st.dataframe(df_raw.head())

        try:
            df_ready = sanitize_and_prepare(df_raw)
        except Exception as e:
            st.error(f"Preprocessing error: {e}")
            st.stop()

        st.write("Preview after cleaning (first rows):")
        st.dataframe(df_ready.head())

        if st.button("Run batch predictions"):
            try:
                preds = predict_df(model, df_ready)
                df_out = df_raw.copy().reset_index(drop=True)
                df_out["predicted_calories"] = preds
                st.success("Batch predictions complete.")
                st.dataframe(df_out.head())
                # Allow download
                csv_bytes = df_out.to_csv(index=False).encode("utf-8")
                st.download_button(
                    label="Download predictions CSV",
                    data=csv_bytes,
                    file_name="predictions_with_calories.csv",
                    mime="text/csv",
                )
            except Exception as e:
                st.error(f"Batch prediction error: {e}")

# ---------- Footer ----------
st.markdown("---")
st.info("If your model is large (>>100MB), consider hosting the model elsewhere and loading it at runtime.")
st.markdown(
    """
**Notes / Troubleshooting**
- If the app says "Missing required columns", ensure your CSV columns match the names listed above or rename columns accordingly.
- You can upload the model directly here if it's not in /models.
- If you used a different pipeline (e.g. different categorical encoder), predictions may differ; ensure the model you upload is the pipeline saved by `joblib.dump(...)` in your training script.
"""
)
