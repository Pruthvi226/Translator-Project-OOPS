"""Inspect research resources from the Python environment that will train models."""
import argparse
import os
import platform
import shutil
import subprocess
from importlib import metadata
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .data import write_json

MODEL_HUB = "https://huggingface.co/api/models/FacebookAI/xlm-roberta-base"


def inspect(workspace):
    import torch

    packages = ("torch", "transformers", "numpy", "scipy", "scikit-learn", "pyarrow")
    available = torch.cuda.is_available()
    gpus = []
    for index in range(torch.cuda.device_count() if available else 0):
        free, total = torch.cuda.mem_get_info(index)
        gpus.append({"name": torch.cuda.get_device_name(index), "free_bytes": free, "total_bytes": total})

    try:
        with urlopen(Request(MODEL_HUB, method="HEAD"), timeout=5) as response:
            network = {"model_hub_reachable": True, "status": response.status}
    except HTTPError as error:
        network = {"model_hub_reachable": True, "status": error.code}
    except (URLError, OSError) as error:
        network = {"model_hub_reachable": False, "error_type": type(error).__name__}

    return {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "packages": {name: metadata.version(name) for name in packages},
        "logical_cpus": len(os.sched_getaffinity(0)),
        "total_ram_bytes": os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE"),
        "workspace_disk_free_bytes": shutil.disk_usage(workspace).free,
        "cuda_available": available,
        "torch_cuda_version": torch.version.cuda,
        "gpus": gpus,
        "network": network,
        "git_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--workspace", type=Path, default=Path.cwd())
    arguments = parser.parse_args()
    write_json(arguments.output, inspect(arguments.workspace))
