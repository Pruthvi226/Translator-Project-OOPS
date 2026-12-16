import hashlib
import json

from backend.app.routes.quality import Predictor
from backend.app.services.quality_features import features


BODY = {"source": "Room 17", "translation": "कमरा १७", "source_lang": "en", "target_lang": "hi"}
PATH = "/api/v1/quality/estimate"


def test_quality_disabled_and_auth(client, auth):
    assert client.post(PATH, json=BODY).status_code == 401
    assert client.post(PATH, json=BODY, headers=auth).status_code == 404
    caps = client.get("/api/v1/quality/capabilities", headers=auth).json()
    assert caps == {"enabled": False, "supported_pairs": [], "ready": False, "artifact_version": None}


def test_quality_inference_and_artifact_integrity(setup, auth, tmp_path):
    client, _, app, _ = setup
    assert features(BODY["source"], BODY["translation"])[8] == 0
    mock_artifact = {"schema": 1, "direction": "en-hi", "scope": "licensed_research",
                     "weights": [0] * 12, "intercept": 1, "offset": 0, "slope": 1, "threshold": 0.5}
    artifact = tmp_path / "fixture.json"
    data = json.dumps(mock_artifact).encode()
    artifact.write_bytes(data)
    settings = app.state.settings.model_copy(update={
        "quality_artifact_sha256": hashlib.sha256(data).hexdigest(), "quality_artifact_path": str(artifact)
    })
    app.state.quality = Predictor(settings)
    assert client.post(PATH, json={**BODY, "target_lang": "fr"}, headers=auth).status_code == 422
    result = client.post(PATH, json=BODY, headers=auth).json()
    assert result["status"] == "scored"
    assert result["decision"] == "review"
    assert result["risk"] > 0.5
    assert client.get("/api/v1/history", headers=auth).json() == []
    artifact.write_bytes(data + b" ")
    app.state.quality = Predictor(settings)
    assert client.post(PATH, json=BODY, headers=auth).json()["reason"] == "artifact_unready"
