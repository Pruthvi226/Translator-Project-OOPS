# Applied Scientist interview preparation

### 1. What is the prediction target?

Whether the publisher’s standardized human direct-assessment score for a candidate is below −0.5.

### 2. Why reference-free?

Production candidates generally have no human reference. A model can still compare the source with the candidate.

### 3. What does direct assessment measure?

A human judgment of overall translation quality on a rating scale. Standardization can account for annotator scale differences.

### 4. How does MQM differ?

MQM identifies and categorizes error spans and severity. A low standardized DA label is a different construct.

### 5. What does post-edit distance measure?

The effort proxy computed from edits needed to reach a post-edit. It depends on editor choices and tokenization.

### 6. Why choose English–Hindi first?

The pinned release provides genuine human labels, and one direction makes provider, script and domain effects easier to study.

### 7. What are the four partitions used for?

Training fits parameters. Validation selects configurations. Calibration fits probabilities and thresholds. Test provides an out-of-development estimate.

### 8. Why group source sentences?

Associated candidates share content and can expose the same template or semantics across otherwise distinct rows.

### 9. How do deletion signatures help?

Two longer sources can share a signature after deleting one token, allowing some close lexical variants to be linked.

### 10. What overlaps remain?

Paraphrases, reordered clauses, reused contexts with missing document IDs and pretrained-model exposure can escape this check.

### 11. What does a manifest protect?

It binds provenance, evidence scope, seed, counts and partition bytes to digests, so accidental changes are detectable.

### 12. Why compare structural and sparse models?

Structural features capture interpretable checks. Character n-grams capture script, style and lexical regularities at low compute cost.

### 13. Why fit TF–IDF on train only?

Vocabulary and document frequencies otherwise reflect validation or test distributions.

### 14. What does C do?

Larger C weakens L2 regularization in the logistic fit.

### 15. What can make structural signals wrong?

Equivalent Hindi renderings can spell numerals differently, valid transliteration can mix scripts, and legitimate emphasis can repeat phrases.

### 16. Why XLM-R?

Multilingual pretraining gives the jointly encoded English and Hindi tokens contextual representations.

### 17. Why jointly encode the pair?

Cross-attention can model token interactions between source and candidate, at a higher cost than independently encoded text.

### 18. What did the encoder ablation isolate?

The change from a frozen encoder to updating the top two layers, with the same source partitions and binary head family.

### 19. What do multiple training seeds quantify?

Sensitivity to training randomness on validation. The seed fixed in advance alone represents the primary held-out model.

### 20. How is binary cross-entropy calculated?

For logit z and target y, the stable form is softplus(z) minus y times z.

### 21. Why accumulate gradients?

Several microbatches approximate one larger update within limited activation memory. Normalize by the actual window size.

### 22. Why scale FP16 gradients?

Scaling reduces gradient underflow. The scaler unscales and can skip updates if it detects overflow.

### 23. What influences model runtime?

Token counts, dynamic padding, attention complexity, batching, checkpoint I/O and hardware.

### 24. What is temperature scaling?

Divide logits by a positive scalar fitted to calibration negative log-likelihood.

### 25. Does calibration improve AP?

Positive monotone scaling preserves rank in exact arithmetic. Rounded or saturated scores can create ties.

### 26. How do Platt and isotonic scaling differ?

Platt fits an affine logistic map. Isotonic learns a nondecreasing mapping with greater flexibility and data demands.

### 27. What is the Brier score?

The average squared error between probabilities and binary outcomes.

### 28. Why report log loss too?

It penalizes extreme confidence on wrong predictions more severely and measures a separate aspect of probability quality.

### 29. What limits ECE?

Bin choice, occupancy and sample size affect it, and average calibration can hide subgroup errors.

### 30. Why use AP as the primary metric?

It summarizes positive retrieval over recall and is interpretable against the positive prevalence.

### 31. What does ROC-AUC measure?

The probability a random positive ranks above a random negative, with half credit for ties.

### 32. What does a +0.03 AP gain mean?

Three AP points on the same evaluation distribution and endpoint, distinct from three percentage points of accuracy.

### 33. Why paired bootstrap?

Resampling the same source groups for both methods preserves dependence and estimates uncertainty in their difference.

### 34. What does the interval exclude?

It does not capture retraining randomness or systematic shifts in provider, domain or annotation.

### 35. Why prespecify a primary comparison?

It protects against choosing the best of many observed held-out comparisons. Secondary analyses stay descriptive.

### 36. What is selective risk?

The fraction of accepted translations with the low-DA label. Coverage is the fraction accepted.

### 37. How do ties affect risk–coverage?

Accepting a whole equal-score group makes the curve invariant to arbitrary ordering within ties.

### 38. Why does entropy peak at 0.5?

The two binary outcomes have equal predicted probability there. Entropy alone does not identify epistemic uncertainty.

### 39. When would the router pay for fallback?

When a policy’s estimated incremental reduction in expected loss justifies the additional cost and latency.

### 40. Why require paired human ratings?

Recording both potential candidates for each source allows consistent counterfactual replay across policies.

### 41. What should a latency benchmark include?

Specify hardware, warm-up, decode parameters, scope and load. Report p50/p95/p99 and throughput.

### 42. Why capture a SacreBLEU signature?

It records choices such as tokenizer, case, reference count and version that materially affect scores.

### 43. What is stored for checkpoint recovery?

Weights, optimizer, scheduler, scaler, RNG state, sampler progress and configuration. Artifacts and metadata are separately hashed.

### 44. How does inference avoid accidental promotion?

The authenticated route is disabled by default, checks the expected digest, and only consumes the approved structural JSON format.

### 45. What changes under provider shift?

Prevalence, error types and conditional score behavior can change. Both ranking and calibration need rechecking.

### 46. What would justify conformal risk control?

Specify a compatible monotone loss and an exchangeable calibration and target population, then validate the decision rule prospectively.

### 47. How would an active-learning study work?

Hide labels in the training pool, reveal only acquired labels, and compare random, uncertainty and diversity strategies at fixed budgets.
