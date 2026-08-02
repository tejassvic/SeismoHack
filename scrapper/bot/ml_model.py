import joblib
import numpy as np
import pandas as pd
import os

# Load model and label encoders from the module directory
_module_dir = os.path.dirname(os.path.abspath(__file__))
model = joblib.load(os.path.join(_module_dir, "..", "urgency_model.pkl"))
label_encoders = joblib.load(os.path.join(_module_dir, "..", "label_encoders.pkl"))

# Define feature columns (same as during training)
FEATURE_COLUMNS = [
    "magnitude", "depth_km", "distance_km",
    "category", "amenity_type",
    "inside_strong_radius", "inside_empirical_radius", "inside_max_radius"
]

# --- Preprocessing helper ---
def preprocess(record):
    category_enc = label_encoders['category'].transform([record['category']])[0]
    amenity_enc = label_encoders['amenity_type'].transform([record['amenity_type']])[0]

    return [
        record['magnitude'],
        record['depth_km'],
        record['distance_km'],
        category_enc,
        amenity_enc,
        record['inside_strong_radius'],
        record['inside_empirical_radius'],
        record['inside_max_radius']
    ]

# --- Predict single record ---
def predict_single(input_dict):
    row = preprocess(input_dict)
    df = pd.DataFrame([row], columns=FEATURE_COLUMNS)
    pred = model.predict(df)[0]
    return label_encoders['urgency_level'].inverse_transform([pred])[0]

# --- Predict multiple records ---
def predict_bulk(dict_list):
    rows = [preprocess(record) for record in dict_list]
    df = pd.DataFrame(rows, columns=FEATURE_COLUMNS)
    preds = model.predict(df)
    return label_encoders['urgency_level'].inverse_transform(preds).tolist()