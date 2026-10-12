"""
Integration tests for FastAPI endpoints and workflow orchestration.
"""

import pytest
from fastapi.testclient import TestClient
from api.main import app
from core.data.presets import get_preset_households

client = TestClient(app)


def test_api_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "online"
    assert "version" in data


def test_api_presets_endpoint():
    response = client.get("/api/presets")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 3
    assert data[0]["household_id"] == "HH-PUNE-3BHK-TECH"


def test_api_workflow_run_endpoint():
    presets = get_preset_households()
    sample = presets[0].model_dump()

    response = client.post("/api/workflow/run", json=sample)
    assert response.status_code == 200
    data = response.json()
    assert "profile" in data
    assert "forecast" in data
    assert "final_action_plan" in data
    assert "verification" in data
    assert data["verification"]["is_certified"] is True
    assert len(data["deliberation_history"]) >= 1


def test_frontend_index_served():
    response = client.get("/")
    assert response.status_code == 200
    assert "Topic 20" in response.text or "react" in response.text.lower()
