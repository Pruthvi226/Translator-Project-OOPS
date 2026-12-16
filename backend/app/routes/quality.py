"""Opt-in translation quality scoring isolated from the translation request."""
import asyncio
import hashlib
import json
import math
import re
from time import perf_counter
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator

from ..security import current_user
from ..services.quality_features import FEATURE_COUNT, score
from ..services import sparse_quality

router = APIRouter(prefix="/api/v1/quality", dependencies=[Depends(current_user)])


class QualityRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    source: str = Field(min_length=1, max_length=2000)
    translation: str = Field(min_length=1, max_length=2000)
    source_lang: Literal["en"]
    target_lang: Literal["hi"]

    @field_validator("source", "translation")
    @classmethod
    def nonempty(cls, value):
        if not value.strip():
            raise ValueError("Text must contain non-whitespace characters")
        return value


class Predictor:
    def __init__(self, settings):
        self.kind = settings.quality_model
        self.version = settings.quality_artifact_sha256
        self.path = settings.quality_artifact_path
        self.artifact = None
        self.in_flight = 0
        self.load_lock = asyncio.Lock()

    def load(self):
        if not re.fullmatch("[0-9a-f]{64}", self.version) or not self.path:
            raise ValueError("Missing artifact pin")
        limit = 4 * 1024**2 if self.kind == "char_tfidf" else 16_384
        with Path(self.path).open("rb") as stream:
            raw = stream.read(limit + 1)
        if len(raw) > limit or hashlib.sha256(raw).hexdigest() != self.version:
            raise ValueError("Artifact size or digest mismatch")
        artifact = json.loads(raw)
        if not isinstance(artifact, dict):
            raise ValueError("Malformed artifact")
        if self.kind == "char_tfidf":
            return sparse_quality.validate(artifact)
        if (artifact.get("schema") != 1 or artifact.get("direction") != "en-hi"
                or artifact.get("scope") != "licensed_research"):
            raise ValueError("Artifact is incompatible with the serving scope")
        weights = artifact.get("weights")
        if not isinstance(weights, list) or len(weights) != FEATURE_COUNT:
            raise ValueError("Wrong number of weights")
        values = weights + [artifact.get(k) for k in ("intercept", "slope", "offset", "threshold")]
        if any(type(x) not in (float, int) or not math.isfinite(x) or abs(x) > 1e6 for x in values):
            raise ValueError("Invalid artifact values")
        if artifact["slope"] <= 0 or not 0 <= artifact["threshold"] <= 1:
            raise ValueError("Invalid calibration")
        return artifact

    async def infer(self, body):
        if self.artifact is None:
            async with self.load_lock:
                if self.artifact is None:
                    self.artifact = await asyncio.to_thread(self.load)
        if self.kind == "char_tfidf":
            raw = await asyncio.to_thread(sparse_quality.logit, self.artifact, body.source, body.translation)
            return raw, None
        risk = await asyncio.to_thread(score, self.artifact, body.source, body.translation)
        return risk, self.artifact["threshold"]


def unavailable(reason, version):
    return {"status": "unavailable", "reason": reason, "artifact_version": version or None,
            "risk": None, "threshold": None, "decision": None}


@router.get("/capabilities")
def capabilities(request: Request, user=Depends(current_user)):
    predictor = request.app.state.quality
    response = {"enabled": predictor is not None, "supported_pairs": [["en", "hi"]] if predictor else [],
            "ready": predictor is not None and predictor.artifact is not None,
            "artifact_version": (predictor.version or None) if predictor else None}
    if predictor and predictor.kind == "char_tfidf" and request.app.state.settings.routing_allowed(user.id):
        response["experimental_routing"] = True
    return response


@router.post("/estimate")
async def estimate(body: QualityRequest, request: Request):
    predictor = request.app.state.quality
    if predictor is None:
        raise HTTPException(404, "Quality scoring disabled")
    if predictor.in_flight >= 2:
        return unavailable("busy", predictor.version)
    predictor.in_flight += 1
    started = perf_counter()

    async def bounded_work():
        try:
            return await predictor.infer(body)
        except (OSError, KeyError, AttributeError, TypeError, ValueError, OverflowError):
            return None
        finally:
            predictor.in_flight -= 1

    # A timeout must not release the permit while the worker still owns CPU work.
    task = asyncio.create_task(bounded_work())
    request.app.state.quality_tasks.add(task)
    task.add_done_callback(request.app.state.quality_tasks.discard)
    try:
        result = await asyncio.wait_for(asyncio.shield(task), 1 if predictor.kind == "char_tfidf" else 0.15)
    except TimeoutError:
        return unavailable("timeout", predictor.version)
    if result is None:
        return unavailable("artifact_unready", predictor.version)
    risk, threshold = result
    if predictor.kind == "char_tfidf":
        return {"status": "scored", "artifact_version": predictor.version, "model": "char_tfidf",
                "direction": "en-hi", "experimental": True, "raw_score": risk, "risk": None,
                "threshold": None, "decision": "review", "calibration_status": "unvalidated_for_live_traffic",
                "limitation": "A larger score indicates poorer historical DA ranking. This score is not a probability.",
                "latency_ms": round((perf_counter() - started) * 1000, 2)}
    return {"status": "scored", "artifact_version": predictor.version, "risk": risk,
            "threshold": threshold, "decision": "review" if risk > threshold else "pass"}
