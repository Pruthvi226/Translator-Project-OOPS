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

## SARR follow-up questions

### 48. Why can low validation AP coexist with higher historical test AP?

AP depends on precision at each recall. At fixed true-positive and false-positive rates, precision is π·TPR divided by π·TPR + (1−π)·FPR. The historical test prevalence is much higher, so compare methods within the same partition. Follow-up: ROC-AUC removes that direct prevalence dependence only if conditional score distributions stay stable.

### 49. What evidence suggests the first XLM-R run was underoptimized?

Seed 17 moved from 0.202 validation AP at epoch one to 0.347 at epoch five. A longer schedule also changes the warm-up and decay timeline, so its benefit cannot be attributed solely to epoch count.

### 50. Why keep the old test out of SARR?

Its outcomes motivated SARR and showed the calibration failure. Repeated iteration informed by those outcomes can overfit even without passing test rows to the optimizer.

### 51. What do the source-only and shuffled controls show?

They retain validation signal above prevalence, proving the classifier can predict some low-DA outcomes without observing the true source alignment. They do not identify the causal shortcuts or establish provider leakage.

### 52. How do label, covariate and concept shift differ?

Label shift changes P(Y) with P(X|Y) fixed. Covariate shift changes P(X) with P(Y|X) fixed. Concept shift changes P(Y|X). These are conditional assumptions; observing only P(X) or a prevalence difference cannot identify all three.

### 53. Derive prior odds correction.

Bayes gives odds(Y=1|x) = likelihood ratio P(x|1)/P(x|0) times prior odds. With a fixed likelihood ratio, target posterior odds are source posterior odds multiplied by the target-to-source prior odds ratio.

### 54. Why can BBSE be numerically unstable?

Its soft binary estimator divides a target-minus-negative mean difference by the source positive-minus-negative score separation. Small separation amplifies sample noise and can produce estimates outside [0,1].

### 55. How does EM estimate prevalence without target labels?

Use a current candidate target prior in odds correction to compute soft labels, then replace the prior with their mean. The iteration depends on calibrated source posteriors and stable class-conditionals.

### 56. What did SARR measure about shift alarms?

Alarm rates were 10%, 42% and 91% for 12%, 25% and 50% simulated low-DA prevalence. Repeated draws share a small source pool, so the rates are descriptive.

### 57. Why did BBSE help only at the strongest intervention?

Noisy small-batch target means and imperfect source calibration can overcorrect mild shifts. The observed estimated priors overshot on average. This is empirical evidence from controlled resampling.

### 58. Why use four groups of roles for fusion?

Fitting the gate, calibrating its scores, selecting thresholds and evaluating on separate groups prevents a later uncertainty claim from reusing labels that trained or selected the policy.

### 59. Why does the Brier interval matter for model promotion?

The paired difference estimate is small, and its interval crosses zero. The experiment is also development-only and compares calibrated fusion with raw classical, so it cannot isolate the gate's causal gain.

### 60. How would LoRA change the experiment?

It freezes the base weight and learns a low-rank update BA, usually on selected attention projections. Compare trainable parameters, activation memory and measured AP on the same validation split before adding another model.

### 61. What does a finite-sample cutoff with zero coverage tell you?

No tested threshold met the bound for a nonempty accepted set. Observed selective risk is undefined there. Counting zero errors as zero risk would be misleading.

### 62. Why did the routing policy have worse p95 than NLLB alone?

An escalated request includes both Marian and NLLB generation. Tail latency compounds when slower or longer examples preferentially escalate. The benchmark excluded QE serving and queueing overhead.

### 63. Why is the chrF++ oracle non-deployable?

It chooses after seeing both candidate outcomes relative to the human reference. It measures an upper ceiling for that automatic metric and serves only as a diagnostic.

### 64. What would support a production reliability claim?

Prospectively freeze model and thresholds, gather representative matched bilingual evaluations, verify calibration and nonzero coverage against risk budgets, then measure actual workload, provider failure cases and operational rollback.

### 65. Why isolate an optional adapter in the CPU profile?

The default build excludes an advisory-bearing dependency. Opt-in installation preserves compatibility, while the capability registry checks availability and the provider retains a deadline.
