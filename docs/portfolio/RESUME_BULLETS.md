# Evidence-backed resume bullets

- Built and evaluated a reference-free English–Hindi translation quality pipeline on 7,697 prepared human-rated candidates, with source-group leakage checks and independent fit, selection, calibration and test partitions.
- Compared L2 logistic character TF–IDF against pretrained XLM-R across three training seeds. The selected sparse model reached 0.746 held-out AP versus 0.615 for the fixed neural comparison on 1,019 candidates.
- Quantified a −0.131 neural-minus-classical AP difference with 10,000 paired bootstrap draws and documented calibration degradation under a development-to-test prevalence shift.
- Published measured comparison, calibration and selective-risk results in a React Research Lab backed by checksummed experiment metadata and preserved the authenticated opt-in FastAPI serving contract.

## SARR release variants

- Rebuilt a 7,697-candidate English–Hindi QE benchmark with identical data and classical model hashes, and used a four-role source-group split for fusion, calibration, cutoff selection and exploratory analysis.
- Extended XLM-R development AP from 0.202 at the first epoch to 0.347 after five epochs in the fixed seed-17 configuration, and reported variability across three T4 runs.
- Implemented label-shift correction and selective prediction, measuring Brier 0.257 versus 0.334 under a 50% simulated low-DA prior and documenting failures at milder shifts.
- Published a React sandbox with matched Marian and NLLB replay over 64 references, exposing quality, tail latency and coverage trade-offs from real outputs.
