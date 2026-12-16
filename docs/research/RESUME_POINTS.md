# Resume-ready evidence

- Reproduced an English–Hindi translation quality-estimation pipeline on 7,697 human-rated candidates, with source-group isolation across training, validation, calibration and test.
- Compared restored structural and character-based logistic estimators on 1,019 historical held-out candidates. The char TF–IDF model improved AP from 0.7278 to 0.7453, with a paired 95% interval of +0.0042 to +0.0310.
- Corrected UTF-8 handling across the reproducibility pipeline, restoring native Windows training and checksum-verified rescoring of both classical exports.
- Ran NLLB on 9,108 FLORES-200 directional cases across nine translation directions, with pinned digests, resumable outputs, full-cohort BLEU/chrF++ and GPU resource records.
- Evaluated a frozen reference-free Marian-to-NLLB policy on 1,012 FLORES-200 pairs. Improved mean segment chrF++ by 3.24 over matched random at 26.1% NLLB use (paired 95% CI +2.30 to +4.18).
- Increased measured Marian throughput from 6.67 to 20.97 examples/s on a matched 384-sentence development pilot, with a 0.08-point corpus chrF++ decrease.
- Trained 32,768 LoRA parameters on 593 English–Hindi development pairs, then restored the selected checkpoint and raised corpus chrF++ from 31.33 to 32.09 on 1,012 held-out translations.
- Verified real Marian translation, authenticated history and pinned QE scoring through FastAPI. Validated the React research dashboard with component and desktop/mobile browser tests.

[Human QE evidence](results/indicqe-windows-recheck.json) · [Benchmark runner](../../research/multilingual.py) · [Cascade experiment](../../research/flores_routing.py)
