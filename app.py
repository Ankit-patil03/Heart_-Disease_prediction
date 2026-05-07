"""
Heart Disease Prediction — Flask Backend
Loads the trained Random Forest model and exposes a /predict endpoint.
"""

from flask import Flask, render_template, request, jsonify
import joblib
import pandas as pd
import numpy as np
import os

app = Flask(__name__)

# ------------------------------------------------------------------
# Load model artifacts ONCE at startup (not on every request)
# ------------------------------------------------------------------
MODEL_DIR = os.path.join(os.path.dirname(__file__), 'model')

model          = joblib.load(os.path.join(MODEL_DIR, 'heart_model.pkl'))
scaler         = joblib.load(os.path.join(MODEL_DIR, 'scaler.pkl'))
feature_list   = joblib.load(os.path.join(MODEL_DIR, 'feature_list.pkl'))
scale_cols     = joblib.load(os.path.join(MODEL_DIR, 'scale_cols.pkl'))
column_medians = joblib.load(os.path.join(MODEL_DIR, 'column_medians.pkl'))

print(f"[startup] Model loaded. Expects {len(feature_list)} features.")


# ------------------------------------------------------------------
# Build a single-row dataframe from the user's form inputs.
# This mirrors the preprocessing your notebook did.
# ------------------------------------------------------------------
def build_feature_row(user_input: dict) -> pd.DataFrame:
    """
    user_input keys (from the HTML form):
      age, sex, height, weight, systolic_bp, diastolic_bp,
      cholesterol, glucose, max_heart_rate, smoking, alcohol,
      physically_active
    """
    # Start with a row of medians for every column the model knows about.
    row = dict(column_medians)

    # ---- raw inputs from the form ----
    age            = float(user_input['age'])
    sex            = int(user_input['sex'])
    height         = float(user_input['height'])
    weight         = float(user_input['weight'])
    systolic_bp    = float(user_input['systolic_bp'])
    diastolic_bp   = float(user_input['diastolic_bp'])
    cholesterol    = float(user_input['cholesterol'])
    glucose        = float(user_input['glucose'])
    max_heart_rate = float(user_input['max_heart_rate'])
    smoking        = int(user_input['smoking'])
    alcohol        = int(user_input['alcohol'])
    physically_active = int(user_input['physically_active'])

    # ---- store raw values where the column exists ----
    row['age']            = age
    row['sex']            = sex
    row['height']         = height
    row['weight']         = weight
    row['resting_bp']     = systolic_bp
    row['diastolic_bp']   = diastolic_bp
    row['cholesterol']    = cholesterol
    row['max_heart_rate'] = max_heart_rate
    row['smoking']        = smoking
    row['alcohol']        = alcohol
    row['physically_active'] = physically_active
    if 'glucose' in row:
        row['glucose'] = glucose

    # ---- BMI ----
    height_m = height / 100.0
    bmi = weight / (height_m ** 2) if height_m > 0 else 25.0
    if 'bmi' in row:
        row['bmi'] = bmi

    # ---- "source" — pretend the request looks like cardio data (largest set) ----
    if 'source' in row:
        row['source'] = 2  # cardio

    # ---- Scale numerical columns (must use the SAME scaler from training) ----
    row_df = pd.DataFrame([row])
    cols_to_scale = [c for c in scale_cols if c in row_df.columns]
    row_df[cols_to_scale] = scaler.transform(row_df[cols_to_scale])

    # ---- Engineered features (computed AFTER scaling, just like the notebook) ----
    if 'pulse_pressure' in row_df.columns or 'pulse_pressure' in feature_list:
        row_df['pulse_pressure'] = row_df['resting_bp'] - row_df['diastolic_bp']

    if 'heart_rate_reserve' in row_df.columns or 'heart_rate_reserve' in feature_list:
        # Note: age is already scaled, so this is approximate — same as notebook
        row_df['heart_rate_reserve'] = (220 - row_df['age']) - row_df['max_heart_rate']

    if 'cholesterol_age_ratio' in row_df.columns or 'cholesterol_age_ratio' in feature_list:
        row_df['cholesterol_age_ratio'] = row_df['cholesterol'] / (row_df['age'] + 1e-5)

    if 'lifestyle_risk' in feature_list:
        row_df['lifestyle_risk'] = smoking + alcohol + physically_active

    # Categorical engineered features (binned on scaled values, matches notebook bins)
    def bin_4(val):
        if val <= -1: return 0
        if val <= 0:  return 1
        if val <= 1:  return 2
        return 3

    if 'age_group' in feature_list:
        row_df['age_group'] = bin_4(row_df['age'].iloc[0])
    if 'bmi_category' in feature_list and 'bmi' in row_df.columns:
        row_df['bmi_category'] = bin_4(row_df['bmi'].iloc[0])
    if 'bp_risk' in feature_list:
        row_df['bp_risk'] = bin_4(row_df['resting_bp'].iloc[0])

    # ---- Make sure every feature the model expects exists ----
    for feat in feature_list:
        if feat not in row_df.columns:
            row_df[feat] = column_medians.get(feat, 0)

    # ---- Return ONLY the 25 features in the EXACT order the model expects ----
    return row_df[feature_list]


# ------------------------------------------------------------------
# Routes
# ------------------------------------------------------------------
@app.route('/')
def index():
    return render_template('index.html')


@app.route('/predict', methods=['POST'])
def predict():
    try:
        data = request.get_json() if request.is_json else request.form.to_dict()

        X_user = build_feature_row(data)
        prediction = int(model.predict(X_user)[0])
        probability = float(model.predict_proba(X_user)[0][1])

        # Risk band for the UI
        if probability < 0.30:
            risk_level = "Low"
        elif probability < 0.60:
            risk_level = "Moderate"
        else:
            risk_level = "High"

        return jsonify({
            'success': True,
            'prediction': prediction,
            'probability': round(probability * 100, 1),
            'risk_level': risk_level,
            'message': 'High likelihood of heart disease' if prediction == 1
                       else 'Low likelihood of heart disease'
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400


@app.route('/health')
def health():
    """Quick check that the deployment is alive."""
    return jsonify({'status': 'ok', 'features': len(feature_list)})


if __name__ == '__main__':
    # For local dev only. Render uses gunicorn (see Procfile).
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
