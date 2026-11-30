"""Small reproducible infrastructure benchmark with a mocked translator."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import json
from pathlib import Path
import resource
from statistics import quantiles
from tempfile import TemporaryDirectory
from time import perf_counter

from PIL import Image, ImageDraw, ImageFont

from backend.app.services.media import extract_image
from tests.conftest import account, setup


def summary(samples):
    cuts = quantiles(samples, n=100, method="inclusive")
    return {f"p{percent}_ms": round(cuts[percent - 1], 2) for percent in (50, 95, 99)}


def benchmark(output):
    started = perf_counter()
    with TemporaryDirectory() as directory:
        fixtures = setup.__wrapped__(Path(directory))
        client, _, _, _ = next(fixtures)
        startup_ms = (perf_counter() - started) * 1000
        try:
            auth = account(client)
            payload = {"text": "Hello", "src_lang": "en", "target_lang": "hi"}
            image = Image.new("RGB", (800, 150), "white")
            font = ImageFont.load_default(size=64)
            ImageDraw.Draw(image).text((20, 20), "FluentFlow 123", font=font, fill="black")
            stream = BytesIO()
            image.save(stream, format="PNG")
            ocr_ms = []
            for _ in range(5):
                before = perf_counter()
                assert "123" in extract_image(stream.getvalue())
                ocr_ms.append((perf_counter() - before) * 1000)

            def translate(_):
                before = perf_counter()
                response = client.post("/api/v1/translate", json=payload, headers=auth)
                return (perf_counter() - before) * 1000, response.status_code

            benchmark_data = {}
            for concurrency in (1, 4):
                with ThreadPoolExecutor(max_workers=concurrency) as pool:
                    records = list(pool.map(translate, range(30)))
                benchmark_data[str(concurrency)] = {
                    **summary([latency for latency, _ in records]), "n": len(records),
                    "errors": sum(status != 200 for _, status in records)}
            readiness = []
            for _ in range(20):
                before = perf_counter()
                assert client.get("/ready").status_code == 200
                readiness.append((perf_counter() - before) * 1000)
            result = {"scope": "native_sqlite_testclient_mock_translation_real_ocr",
                      "startup_ms_excluding_imports": round(startup_ms, 2), "translation": benchmark_data,
                      "readiness": summary(readiness), "ocr_n": len(ocr_ms), "ocr": summary(ocr_ms),
                      "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
            output.write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")
        finally:
            fixtures.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    benchmark(**vars(parser.parse_args()))
