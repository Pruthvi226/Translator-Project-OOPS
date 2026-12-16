import asyncio
import hashlib
import json

import pytest
from sqlalchemy import select

from backend.app.ai.providers import Completion
from backend.app.database import Record, User, make_engine
from backend.app.migrations import migrate, versions
from backend.app.routes.quality import Predictor
from backend.app.schemas import TranslationOutput
from backend.app.services.sparse_quality import logit, validate


def artifact():
    return {"scale": [1] * 12, "mean": [0] * 12, "intercept": -1,
            "weights": [0] * 12 + [2, 3],
            "text": {"source": {"vocabulary": {"abc": 0}, "idf": [3]},
                     "hypothesis": {"vocabulary": {"नमस": 0}, "idf": [2]}}}


def test_sparse_artifact_scoring():
    model = validate(artifact())
    assert logit(model, "ABC ABC", "नमस्ते") == pytest.approx(4)
    assert logit(model, "unseen", "कोई") == -1
    model["text"]["source"]["vocabulary"]["abc"] = 1
    with pytest.raises(ValueError, match="vocabulary"):
        validate(model)


def test_logout_revokes_only_one_token(client):
    credentials = {"email": "revocation@example.com", "password": "long-password-for-test"}
    first = client.post("/api/v1/auth/signup", json=credentials).json()["access_token"]
    second = client.post("/api/v1/auth/login", json=credentials).json()["access_token"]
    headers = lambda token: {"Authorization": f"Bearer {token}"}  # noqa: E731
    assert first != second
    assert client.post("/api/v1/auth/logout", headers=headers(first)).status_code == 204
    assert client.get("/api/v1/me", headers=headers(first)).status_code == 401
    assert client.get("/api/v1/me", headers=headers(second)).status_code == 200


def test_migration_adopts_existing_schema(tmp_path):
    engine = make_engine(f"sqlite:///{tmp_path / 'migration.db'}")
    with engine.begin() as conn:
        User.__table__.create(conn)
        Record.__table__.create(conn)
        conn.execute(User.__table__.insert().values(id="existing", email="existing@example.com",
                                                    name="Existing", preferences={}, password_hash="fixture"))
    migrate(engine)
    migrate(engine)
    with engine.connect() as conn:
        assert set(conn.scalars(select(versions.c.version))) == {1, 2}
        assert conn.scalar(select(User.name)) == "Existing"


class Model:
    supports_tone = False

    def __init__(self, name, output, delay=0):
        self.name, self.output, self.delay, self.calls = name, output, delay, 0

    async def translate(self, *args):
        self.calls += 1
        await asyncio.sleep(self.delay)
        return Completion(TranslationOutput(translated_text=self.output, detected_language="en"))


def initialize_route(setup, auth, tmp_path, deadline=10):
    client, _, app, _ = setup
    user_id = client.get("/api/v1/me", headers=auth).json()["id"]
    model = tmp_path / "tfidf.json"
    data = json.dumps(artifact()).encode()
    model.write_bytes(data)
    app.state.settings = app.state.settings.model_copy(update={
        "enable_experimental_routing": True, "routing_allowed_user_ids": user_id,
        "routing_timeout": deadline, "quality_model": "char_tfidf",
        "quality_artifact_path": str(model), "quality_artifact_sha256": hashlib.sha256(data).hexdigest(),
    })
    app.state.quality = Predictor(app.state.settings)
    return client, app


def test_live_routing_and_missing_alternative(setup, auth, tmp_path):
    client, app = initialize_route(setup, auth, tmp_path)
    left, right = Model("gemini", "नमस्ते"), Model("marian", "शुभ दिन")
    app.state.translator.providers = {"gemini": left, "marian": right}
    endpoint = "/api/v1/translation/route"
    body = {"text": "ABC"}
    assert client.post(endpoint, headers=auth, json={"text": "one\ntwo"}).status_code == 422
    result = client.post(endpoint, headers=auth, json=body).json()
    assert result["selected"]["provider"] == "marian" and result["experimental"]
    assert result["shift_correction"] == "unavailable_without_target_batch"
    assert left.calls == right.calls == 1
    del app.state.translator.providers["marian"]
    result = client.post(endpoint, headers=auth, json=body).json()
    assert result["reason"] == "provider_unavailable" and result["selected"]["provider"] == "gemini"


def test_routing_deadline_preserves_initial(setup, auth, tmp_path):
    client, app = initialize_route(setup, auth, tmp_path, deadline=.08)
    left, right = Model("gemini", "नमस्ते"), Model("marian", "शुभ दिन", delay=.2)
    app.state.translator.providers = {"gemini": left, "marian": right}
    result = client.post("/api/v1/translation/route", headers=auth, json={"text": "ABC"}).json()
    assert result["reason"] == "routing_deadline"
    assert result["selected"]["provider"] == "gemini"


def test_media_validation_and_bounded_document_queue(setup, auth):
    from io import BytesIO

    from PIL import Image

    client, _, app, _ = setup
    image = BytesIO()
    Image.new("RGB", (50, 50)).save(image, format="PNG")
    photo = client.post("/api/v1/image/translate", headers=auth,
                        files={"file": ("wrong.jpg", image.getvalue(), "image/jpeg")})
    assert photo.status_code == 422
    app.state.document_jobs = 2
    document = client.post("/api/v1/documents", headers=auth,
                           files={"file": ("example.txt", b"Hello", "text/plain")})
    assert document.status_code == 429


def test_routing_denies_non_allowlisted_account(setup, auth):
    client, _, app, _ = setup
    app.state.settings = app.state.settings.model_copy(update={
        "enable_experimental_routing": True, "routing_allowed_user_ids": "some-other-account-id",
    })
    assert client.get("/api/v1/translation/routing/capabilities", headers=auth).json()["enabled"] is False
    assert client.post("/api/v1/translation/route", headers=auth, json={"text": "Hello"}).status_code == 404
