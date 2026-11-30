# Reproducibility

Start from source revision `191b90d7881d920bc78d1e7fff6daba33cacf4e8` to reproduce the primary run. Keep input text, cache and checkpoints in private experiment storage. Use the committed aggregate manifest and freeze records to verify inputs. See [synthetic smoke and checkpoint instructions](../../research/README.md) for a separate fixture run.

```bash
set -e
run_dir="$(mktemp -d)"
mkdir "$run_dir/raw"
dataset_revision=8ceab5326565ec674ab7b2262e1dee0aeed46804
model_revision=e73636d4f797dec63c3081bb6ed5c7b0bb3f2089
for split in train validation test; do
  curl -fLsS "https://huggingface.co/datasets/surrey-nlp/IndicQE-APE/resolve/$dataset_revision/data/pairs/en-hi/$split.parquet" \
    -o "$run_dir/raw/$split.parquet"
done
python -m research.qe.cli adapt-indicqe "$run_dir/raw" "$run_dir/canonical"
python -m research.qe.cli prepare "$run_dir/canonical/development.jsonl" "$run_dir/canonical/test.jsonl" \
  "$run_dir/canonical/evidence.json" "$run_dir/data"
python -m research.qe.cli train "$run_dir/data" "$run_dir/classical"
for seed in 17 29 43; do
  python -m research.qe.cli train-neural "$run_dir/data" "$run_dir/xlm$seed" \
    --revision "$model_revision" --epochs 1 --seed "$seed"
done
python -m research.qe.cli train-neural "$run_dir/data" "$run_dir/frozen17" \
  --revision "$model_revision" --epochs 1 --layers 0
for variant in xlm17 frozen17; do
  python -m research.qe.cli freeze "$run_dir/data" "$run_dir/classical" "$run_dir/$variant" "$run_dir/$variant-freeze.json"
done
for variant in xlm17 frozen17; do
  python -m research.qe.cli evaluate "$run_dir/data" "$run_dir/classical" "$run_dir/$variant" \
    "$run_dir/$variant-freeze.json" "$run_dir/$variant-report.json" --device cuda
done
```

Run each training command on a single GPU. The experiment used two GPUs for independent runs. The expected effective batch was 32 except for the final partial update. Use the code’s checkpoint hashes to verify stored artifacts. Device kernels, input order and library versions can affect numerical reproducibility.

The aggregate [workspace-copy restore](results/checkpoint-local-restore.json) verified hashes, reloaded optimizer, scheduler, scaler and RNG state through the resume entry point, and regenerated the same threshold and calibration temperature after a completed one-epoch schedule. The earlier interrupted-fixture run exercises continuation into a later epoch. Persistent cross-session restore remains open.

The generation benchmark uses [pinned COMTAIL test CSV](https://huggingface.co/datasets/HimangY/COMTAIL/resolve/aca797fd5fdd2b3d4443dfd832abfda85404cf63/iiith_test.csv). Keep the CSV in temporary data storage and install the metrics dependencies from the research requirements. Run `python -m research.qe.generation /path/to/iiith_test.csv "$run_dir/data" "$run_dir/generation.json" --n 64`. The [generation report](results/generation.json) binds the exact CSV hash, checkpoint revision and metric signatures.

Export the Research Lab with `python -m research.qe.publish_summary`. Provide the corresponding primary and ablation freeze records using `--primary-freeze` and `--ablation-freeze`. The publisher checks the evaluation-to-freeze and freeze-to-fit links before emitting held-out metrics.

From the current research branch, run `python -m research.qe.environment /tmp/fluentflow-resources.json` to inspect the environment before a new run. The [Kaggle resource snapshot](results/kaggle-resources.json) records the two Tesla T4 devices, available memory, CPU, RAM, disk and model-hub connectivity after training. The fit files identify the actual training revision separately.

## SARR exploratory pipeline

Keep the original held-out result sealed as historical evidence. On the current research branch run `research.qe.diagnose` on the prepared data and train seeds 17, 29 and 43 with `--layers 2 --epochs 5`. The comparison uses seed 17. Then run:

```bash
python -m research.qe.sarr_experiment "$run_dir/data" "$run_dir/classical" "$run_dir/xlm17" "$run_dir/sarr-experiment.json"
python -m research.qe.sarr_routing /path/to/iiith_test.csv "$run_dir/data" "$run_dir/classical"   "$run_dir/sarr-routing.json" --light-revision 75d7f7c9232b2891c7d65fe4ef635616c72be867
python -m research.qe.publish_sarr docs/research/results/sarr-experiment.json docs/research/results/sarr-routing.json frontend/src/sarr-results.json
python -m research.qe.plot_sarr docs/research/results docs/research/results/sarr-summary.png
```

The run metadata's Git SHA records the checkout HEAD at execution. These two SARR runs started before their runner files were committed. Their published artifacts also record the commit containing the runner bytes and the runner SHA-256. Checkpoints, raw references and model outputs remain outside Git.
