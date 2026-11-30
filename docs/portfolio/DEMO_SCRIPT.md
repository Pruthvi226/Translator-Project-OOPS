# Five-minute technical demonstration

1. **0:00–1:00** Open Translation Studio and describe the available provider and existing text, document and speech workflows.
2. **1:00–2:00** Navigate to Research Lab. Compare historical AP and calibration. Explain the difference between discrimination and probability quality.
3. **2:00–3:00** Change simulated target prevalence in SARR. Explain the stable class-conditional premise and read the estimator's availability alongside its Brier score.
4. **3:00–4:00** Change the selective risk budget. Explain why a small apparent error fraction does not imply a sufficiently tight upper bound.
5. **4:00–5:00** Compare Marian, NLLB and a replayed policy, then open the versioned aggregate artifacts. Identify the automatic metric and the independent human-evaluation gate.

## Two-minute interview explanation

The first study compared reference-free English–Hindi quality estimators on genuine direct assessments. Character TF–IDF beat one-epoch XLM-R on the historical test, and validation-to-test prevalence changed sharply. I preserved that test and ran a development-only diagnosis: a longer schedule improved neural validation discrimination, and both source-only and candidate-only controls retained predictive signal.

SARR asks how those models behave downstream. It keeps fusion, calibration, policy selection and exploratory scoring separated by source group. It compares unsupervised prior estimates with a deliberately labeled oracle and shows coverage next to risk. The application presents the measurements and matched automatic-metric routing rather than enabling an unverified reliability decision.
