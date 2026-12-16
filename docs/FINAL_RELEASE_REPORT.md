# SARR research and portfolio release

**Scope.** English–Hindi distribution-shift and translation-routing experiments with an offline CPU Research Lab. Historical evaluation is preserved. New work is exploratory. SARR is a named empirical framework; BBSE, EM, sigmoid gating, upper confidence bounds and cascades have prior art.

## Evidence

| Workload | Result |
|---|---|
| IndicQE-APE, English–Hindi, CC BY 4.0 | 7,697 prepared human-rated candidates. Rebuilt manifest and classical artifact hashes matched the previous release. |
| Historical 1,019-pair QE evaluation | Classical AP 0.746 and XLM-R AP 0.615, paired difference −0.131 with 95% interval [−0.164, −0.096]. |
| Development neural tuning | Two-layer XLM-R mean best validation AP 0.344 ± 0.006 across three seeds. Four-layer pilot AP 0.297. |
| SARR probability calibration | At label prevalence 0.50, alarm-gated BBSE Brier 0.257 versus 0.334 uncorrected. At 0.12 and 0.25 it worsened Brier. |
| Fusion and selection | Gate versus raw classical Brier difference −0.00357, 95% interval [−0.01115, 0.00367]. At the 20% budget, 94% coverage at 10.2% observed low-DA. At the 5% and 10% budgets, zero coverage. |
| COMTAIL, CC BY-NC-SA 4.0, paired automatic metric | 64 Marian/NLLB reference pairs. QE routing reached 49.20 mean segment chrF++ versus 46.05 matched random and 59.77 always-NLLB. Routing p95 was 2,022 ms versus 1,395 ms for always-NLLB. |

[Manuscript](research/RESEARCH_MANUSCRIPT.md) · [Evaluation integrity](research/EVALUATION_INTEGRITY.md) · [Novelty](research/NOVELTY_ANALYSIS.md) · [Measured artifacts](research/results/) · [Demo script](portfolio/DEMO_SCRIPT.md)

## Release boundaries

The existing CPU application and authenticated optional structural QE contract are preserved. The Research Lab includes recorded fusion, shift, selective prediction, and routing simulations without heavyweight startup. The optional adapter with the unresolved Python advisory is isolated from the default API lock and image. No SARR model or policy was promoted, and this release made no hosted deployment. A new compatible independent test cohort, qualified human pair reviewers, persistent cross-session restoration, live provider load and production operations remain open. Broader optimization and ablations are itemized in the [release gates](FINAL_ACCEPTANCE_MATRIX.md).

Starting research SHA `bc6fef45cb0f538d513afe962cdf93f90ce56734`. Protected default master SHA `32586615eedb2b317a76206f2b23b5eee3ae071b`. The final release revision and workflow checks are available from the [research branch](https://github.com/Pruthvi226/Translator-Project-OOPS/tree/research/applied-science-upgrade).

Local verification passed 40 Python tests, 18 Vitest tests, 10 Playwright tests, Ruff, the production Vite build and bundle regeneration. Default frontend and Python lock audit snapshots had zero findings. The optional translation-adapter advisory remains open in the opt-in profile. Container and PostgreSQL smoke verification are tracked in the branch CI.

## Live translation and Render preparation

The production package introduces a genuine optional Marian CPU path, a pinned raw TF–IDF live endpoint, guarded experimental routing, persistent sign-out, non-destructive schema versions, one same-origin Docker runtime and a manually triggered Render Blueprint. The previously published research is preserved. [Production audit](engineering/PRODUCTION_READINESS_AUDIT.md) · [Runtime evidence](engineering/evidence/) · [Render setup](engineering/RENDER_DEPLOYMENT.md)

The native English–Hindi provider test passed. No authorized Gemini or Render credentials were available. The external provider gate, hosted HTTPS smoke, resource acceptance and two-provider experiment remain open. [Production gates](FINAL_ACCEPTANCE_MATRIX.md)
