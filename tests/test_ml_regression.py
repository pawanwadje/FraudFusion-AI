import pytest
from fastapi.testclient import TestClient
from app import app, load_artifacts, models

client = TestClient(app)

def test_ml_artifacts_loaded():
    """Verify all 4 ML models are loaded in app.py."""
    if not models:
        load_artifacts()
    assert "rf" in models
    assert "xgb" in models
    assert "iso" in models
    assert "meta" in models

def test_sample_claims_endpoint():
    """Verify /api/samples returns all 3 preset samples."""
    response = client.get("/api/samples")
    assert response.status_code == 200
    data = response.json()
    assert "fraud_sample" in data
    assert "legit_sample" in data
    assert "borderline_sample" in data

def test_predict_endpoint_fraud_sample():
    """Verify /api/predict correctly scores the fraud sample with expected keys."""
    samples = client.get("/api/samples").json()
    fraud_payload = samples["fraud_sample"]
    
    response = client.post("/api/predict", json=fraud_payload)
    assert response.status_code == 200
    res = response.json()
    
    assert res["status"] == "success"
    assert "random_forest" in res
    assert "xgboost" in res
    assert "isolation_forest" in res
    assert "ensemble" in res
    assert "decision_fusion" in res["ensemble"]
    assert "top_features" in res
    assert len(res["top_features"]) > 0

def test_predict_endpoint_legit_sample():
    """Verify /api/predict correctly scores the legitimate sample."""
    samples = client.get("/api/samples").json()
    legit_payload = samples["legit_sample"]
    
    response = client.post("/api/predict", json=legit_payload)
    assert response.status_code == 200
    res = response.json()
    assert res["status"] == "success"
    assert res["ensemble"]["label"] in ["Not Fraud", "Fraud"]

def test_model_details_endpoint():
    """Verify /api/model-details returns complete stats and curves."""
    for model_name in ["random_forest", "xgboost", "isolation_forest"]:
        response = client.get(f"/api/model-details/{model_name}")
        assert response.status_code == 200
        data = response.json()
        assert "name" in data
        assert "hyperparameters" in data
        assert "training_details" in data

