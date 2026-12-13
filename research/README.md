# FluentFlow English–Hindi quality estimation

The multilingual reference benchmark and incremental routing experiment are a
separate workflow. Install the [local experiment versions](requirements-flores.txt)
and an accelerator-compatible PyTorch build, then run from the repository root.

```sh
python -m research.run_all --config research/configs/flores-gpu.json --out research-runs/flores-gpu --fetch
```

The command uses pinned public checkpoints and the official FLORES-200 archive.
The [CPU smoke, optional follow-up experiments and artifact layout](../docs/research/REPRODUCIBILITY_REPORT.md)
document the complete local workflow.

The research path is independent of translation generation. It scores a source and a candidate against a low direct-assessment (DA) label. The initial serving path accepts only a pinned structural model that the operator has separately approved. Runtime scoring is disabled by default.

## Reproduce the synthetic pipeline

Run from the repository root in the Kaggle/VS Code Remote environment. Use the Kaggle-compatible PyTorch build and install the separate research requirements if needed. Record nvidia-smi, Python and package versions, the code revision and the available disk. The fixture runs can use CPU by setting --device cpu. The published WMT datasets and pretrained base model are unnecessary for this smoke.

```bash
set -e
run_dir="$(mktemp -d)"
python -m research.qe.cli demo "$run_dir/raw"
python -m research.qe.cli prepare "$run_dir/raw/development.jsonl" \
  "$run_dir/raw/test.jsonl" "$run_dir/raw/evidence.json" "$run_dir/data"
python -m research.qe.cli train "$run_dir/data" "$run_dir/classical"
python -m research.qe.cli train-neural "$run_dir/data" "$run_dir/neural" \
  --epochs 2 --stop-after-epoch 1
python -m research.qe.cli train-neural "$run_dir/data" "$run_dir/neural" --epochs 2 --resume
python -m research.qe.cli freeze "$run_dir/data" "$run_dir/classical" "$run_dir/neural" "$run_dir/freeze.json"
python -m research.qe.cli evaluate "$run_dir/data" "$run_dir/classical" "$run_dir/neural" \
  "$run_dir/freeze.json" "$run_dir/report.json"
```

Repeat neural training in separate output directories with seeds 29 and 43. The synthetic model uses a randomly initialized two-layer XLM-R with hashed tokens and artificial labels. This exercises training, calibration, export, process restart and paired analysis. It cannot establish translation quality.

## Measured English–Hindi experiment

The licensed IndicQE-APE run uses 7,697 human-rated candidates, including 1,019 publisher-held-out rows. See the [dataset record](../docs/research/DATASET_REPORT.md), [reproduction commands](../docs/research/REPRODUCIBILITY.md) and [model comparison](../docs/research/MODEL_COMPARISON.md). The measured NLLB reference benchmark is separate from QE and routing. The remainder of this README documents the general input contract and the earlier fixture run.

## Prepare licensed training

Record the supported uses, official source, license reference, exact revision and SHA-256 of the release before materializing approved inputs. The CLI accepts canonical JSONL. Required fields are dataset_id, revision, row_id, source, hypothesis and score_std. Optional direction defaults to en-hi. Optional document_id and system_id capture grouping and provenance. Use explicit documentation for the score normalization and rights. The evidence JSON requires scope=licensed_research, descriptive permission, score_definition and provenance, and input_sha256 mapping development and test to their respective SHA-256 digests. This declaration is operator-supplied. The software cannot independently establish usage rights.

Use compatible standardized assessment for label score_std < −0.5. Independently audit WMT23 → WMT24 source/domain overlap, compatible normalization and release terms before running. Preparation groups exact normalized sources, available document links and some longer single-token near matches. The IndicQE adapter handles its pinned publisher format. Separate validation is needed for other releases and broader near-duplicate coverage. Malformed rows are listed by line number. Hard-fail conflicts and duplicate identifiers. Manifests bind grouped partitions to their file digests. Restrict held-out file access separately from development credentials in a confirmatory run. The local fixture CLI leaves it in the same directory with its own digest.

For approved data, use train-neural with --checkpoint FacebookAI/xlm-roberta-base and --revision set to the exact weight revision. Use validation AP to choose the classical family and regularization, freeze the neural experiment selection before accessing test, and choose the calibration cutoff on calibration data. The comparison emits AP, Brier score, log loss, equal-frequency calibration bins, observed coverage/risk and paired group bootstrap. Treat low sample size, systematic duplicate sources and provider shifts as validity risks. Blind and adjudicate separate external provider candidates using qualified bilingual reviewers before any promotion.

[WMT23 QE release](https://github.com/WMT-QE-Task/wmt-qe-2023-data) · [WMT24 QE release](https://github.com/WMT-QE-Task/wmt-qe-2024-data) · [WMT24 QE findings](https://aclanthology.org/2024.wmt-1.3/) · [FLORES+](https://huggingface.co/datasets/openlanguagedata/flores_plus)

## Checkpoint recovery and safe serving

An epoch checkpoint contains model, optimizer, scheduler, scaler, RNG and sampler state and run configuration. Use checksum-verified transfer of latest.pt, best.pt and fit.json to an approved private Kaggle Dataset version or encrypted object-store prefix. Create an immutable manifest of file hashes with code, dataset and environment revisions. Verify the remote copy. Restore from a different authorized Kaggle session, run --resume with matching schedule, and compare predictions and continuation against a control run. The local process restart smoke uses no remote storage. Multi-GPU, automatic OOM recovery and externally persisted restore remain open.

The default API image uses only the structural inference code and JSON export. After external acceptance, configure QUALITY_ENABLED=true, QUALITY_ARTIFACT_PATH and QUALITY_ARTIFACT_SHA256 on an authorized staging instance with a read-only local file. GET /api/v1/quality/capabilities and POST /api/v1/quality/estimate require the existing bearer token. The request fields are source, translation, source_lang=en and target_lang=hi. Only an explicit user action requests the quality score. The endpoint returns scoped risk or an unavailable reason and makes no writes to account history. The API rejects synthetic artifacts. Roll back by disabling QUALITY_ENABLED or pinning the prior promoted artifact. Never load experiment training checkpoints in the API.

## Milestone gates

| Gate | Evidence or outstanding work |
|---|---|
| Repository safety | Ref-specific workflow checks, master SHA and Pages branch policy verified. Research CI should run verification only. Hosted integration settings require owner access when applicable. |
| M1 data and classical | Canonical grouped preparation, train-only transforms, calibrated CPU and sparse exports smoke-tested. Official source adapters, rights, near duplicates and larger real-data benchmarks remain open. |
| M2 neural | T4 smoke fits and process resume run. Licensed pretrained adaptation and persistent storage restoration remain open. |
| M3 scientific | Frozen paired analysis exercised. Real evaluation, representative fairness/error slices, power analysis, ablations, independent review and external risk bounds remain open. |
| M4 app | Authenticated optional API/UI and synthetic artifact rejection. No model promoted. Representative container/host benchmarks remain open. |
| M5 release | Docker/Compose requires external runtime or GitHub CI evidence. Hosted security/load, DB backup restore and promotion authorization remain open. No production release. |

## Verified Kaggle smoke evidence

The run used Python 3.13, PyTorch 2.11.0+cu130 and one Tesla T4, with the second T4 idle. Three seeds (17, 29, 43) ran two epochs. The seed-17 interrupted run resumed in a new local process and reproduced all 39 best-checkpoint tensors exactly against an uninterrupted run. Peak allocated CUDA memory was 19,708,928 bytes per run. The grouped test covered 20 synthetic candidates in 10 groups. The preselected seed-17 neural model had AP 0.3885 versus 1.0000 for the structural baseline. Paired ΔAP was −0.6115, with a synthetic grouped interval of [−0.6269, −0.5516] from 10,000 valid resamples. The fixture intentionally couples labels to number and script errors, favoring the structural baseline. No scientific release gate is satisfied by those numbers.

Local verification passed 30 Python tests, 16 Vitest tests, eight Playwright tests, Ruff and the production frontend build. Docker was absent from the local runner. No live-provider test or production deployment was performed.
