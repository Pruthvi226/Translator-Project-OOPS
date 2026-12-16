# Neural optimization

The two-layer XLM-R schedule was increased from one to at most five epochs, with seed 17 preselected for downstream SARR. Checkpoints were selected by validation AP. The source-revision weights, learning rates, binary loss, warmup schedule family, microbatch of eight and gradient accumulation of four were held to the existing trainer defaults. Increasing the epoch budget also lengthens the learning-rate schedule, so this study does not isolate training duration from its schedule.

| Run | Best validation AP | Peak allocated CUDA | Session |
|---|---:|---:|---:|
| Two layers, seed 17 | 0.3475 | 1.40 GiB | 197.5 s |
| Two layers, seed 29 | 0.3373 | 1.40 GiB | 201.4 s |
| Two layers, seed 43 | 0.3471 | 1.40 GiB | 203.6 s |
| Four layers, seed 17, three-epoch pilot | 0.2973 | 1.73 GiB | 149.0 s |

The two-layer mean best validation AP was 0.3440, with sample SD 0.0057. Seed 17 rose from 0.2021 in the first epoch of the five-epoch schedule to 0.3475 at epoch five. The classical validation benchmark remains 0.3580. This supports sensitivity to optimization budget, while leaving the earlier held-out neural deficit intact. The depth pilot used a different schedule and seed count, so it cannot isolate depth. LoRA, multi-task regression and a task-pretrained external QE checkpoint remain unevaluated. The toolkit kept optimizer, scheduler, scaler and RNG state in local checkpoints. No new cross-session restore was performed. [Seed 17](results/sarr-xl17-fit.json) · [Seed 29](results/sarr-xl29-fit.json) · [Seed 43](results/sarr-xl43-fit.json) · [Depth pilot](results/sarr-xl17-four-fit.json)
