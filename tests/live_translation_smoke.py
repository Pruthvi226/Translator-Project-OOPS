"""Opt-in bounded genuine inference. Run with disposable database settings."""
import argparse
import json
import sys
from time import perf_counter
from uuid import uuid4

from fastapi.testclient import TestClient


def peak_rss_kib():
    if sys.platform == "win32":
        try:
            import psutil
        except ImportError:
            return None
        return psutil.Process().memory_info().peak_wset // 1024
    import resource

    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak // 1024 if sys.platform == "darwin" else peak


def smoke(provider):
    from backend.app.main import app

    settings = app.state.settings
    if settings.environment != "development" or not settings.database_url.startswith("sqlite:"):
        raise SystemExit("Run this smoke against an isolated development SQLite database")
    if provider not in app.state.translator.providers:
        raise SystemExit("Selected translation provider is not configured")

    samples = ["Please open the window.", "Hello, how are you?\nThe meeting starts at nine."]
    with TestClient(app) as client:
        assert client.get("/ready").status_code == 200
        response = client.post("/api/v1/auth/signup", json={
            "name": "Smoke", "email": f"smoke-{uuid4().hex}@example.com", "password": "disposable-smoke-password"})
        response.raise_for_status()
        headers = {"Authorization": "Bearer " + response.json()["access_token"]}
        timings = []
        try:
            for source in samples:
                begin = perf_counter()
                translated = client.post("/api/v1/translate", headers=headers, json={
                    "text": source, "src_lang": "en", "target_lang": "hi", "provider": provider, "allow_fallback": False})
                translated.raise_for_status()
                output = translated.json()
                assert output["providers"] == [provider] and not output["fallback"]
                assert any("\u0900" <= c <= "\u097f" for c in output["translated_text"])
                assert output["translated_text"].count("\n") == source.count("\n")
                timings.append(round((perf_counter() - begin) * 1000, 2))
            assert len(client.get("/api/v1/history", headers=headers).json()) == len(samples)
            qe = client.post("/api/v1/quality/estimate", headers=headers, json={
                "source": source, "translation": output["translated_text"], "source_lang": "en", "target_lang": "hi"})
            quality = qe.json()
            if settings.quality_enabled and settings.quality_model == "char_tfidf":
                assert quality["status"] == "scored" and quality["risk"] is None
            print(json.dumps({"provider": provider, "samples": len(samples), "direction": "en-hi",
                              "request_ms": timings, "peak_rss_kib": peak_rss_kib(),
                              "quality_status": quality.get("status"), "quality_latency_ms": quality.get("latency_ms")}))
        finally:
            client.delete("/api/v1/me", headers=headers).raise_for_status()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", choices=("marian", "gemini"), required=True)
    smoke(**vars(parser.parse_args()))
