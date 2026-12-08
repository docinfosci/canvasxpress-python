# Implementation confirmation — `canvasxpress.eval` against Spec v2

**Confirmed against:** `v2_spec.md` (the contract), section by section.
**Implementation:** commit `3eac8e1` on branch `isaac-plot-builders`, PR #220 targeting `develop`.
**Result: every section of Spec v2 is implemented as written, and every quality gate passes.**

## 1. Goal — done

- `canvasxpress/eval.py` added; seven builders, one per standard model-evaluation plot; each returns a ready `CanvasXpress` object.
- Parity is on the emitted `{data, config}` shape, as §1 requires: the builders compute their own specs in pure Python and never call the JS `*Config` static factory functions (JS-only references). Rendering identity was verified by rendering all seven builders headlessly at 73.8.0 and at the latest edition (75.9.0) — visually identical, correct charts (ROC/PR curves with their reference-line decorations, confusion heatmap with in-cell counts, calibration curve with the Perfect diagonal, two-series learning curve, sorted horizontal importance bars, SHAP beeswarm with the diverging feature-value spectrum).

## 2. Hard constraints — all met

| Constraint | Status |
|---|---|
| Pure-Python metrics, no numpy/scikit-learn | Met — ROC sweep, AUC, AP, ECE, confusion counts, and mean-abs SHAP are pure Python; pandas is used only to acquire columns |
| One data representation end to end | Met — each builder extracts its columns once (`list(...)` / `.values.tolist()`) and then works on plain lists/dicts only |
| Plain built-in config values | Met — no typed config classes instantiated in `eval.py`; configs are ordinary dicts of built-ins |
| Python 3.8 compatibility | Met — `ruff` py38 target clean; `vermin` reports minimum 3.8 for the whole package |
| O(n log n) or better per builder | Met — one sort + single pass in the sweep; O(n) bin/counting passes elsewhere; no per-element pandas access, no repeated column extraction |
| Pass-through `**config` + `render_to` + `title` | Met — caller keys merge over the builder defaults on every builder; computed values preserved unless overridden |
| Engine ≥ 73.8.0, no pin | Met — the package never pins or overrides the caller's URL; default stays the unversioned latest; deficiency is surfaced by the §6 warning |

## 3. Public API — exact match

Signatures as specified, placed in `canvasxpress/eval.py`, with no re-export from `canvasxpress/__init__.py`:

```
cx_roc(data, truth, score, positive=None, title=None, render_to=None, **config)
cx_pr(data, truth, score, positive=None, title=None, render_to=None, **config)
cx_confusion(data, truth, pred, labels=None, title=None, render_to=None, **config)
cx_calibration(data, truth, prob, positive=None, bins=10, title=None, render_to=None, **config)
cx_learning_curve(data, size, train, val, title=None, render_to=None, **config)
cx_importance(data, feature, importance, top=None, title=None, render_to=None, **config)
cx_shap(shap, values, features=None, top=None, title=None, render_to=None, **config)
```

Users import `from canvasxpress.eval import cx_roc, cx_pr, cx_confusion, cx_calibration, cx_learning_curve, cx_importance, cx_shap`.

## 4. Shared helpers — implemented as specified

- `_positive_label(truth, positive=None)` — explicit argument wins; otherwise candidate-list order over `(1, "1", True, "true", "yes", "positive", "pos", "Y")` (not first-seen order); otherwise the largest distinct value; otherwise 1. Precedence documented in the docstring.
- `_sweep(truth, score, positive)` — descending-score sweep with ties collapsed: sorts (score, is-positive) once, then walks accumulating tp/fp in a single pass. Returns `(tps, fps, total_pos, total_neg)` with cumulative counts starting at `[0]`; returns `None` when either class is absent (callers raise `ValueError`).
- `_curve(...)` — unit-square line chart: `Scatter2D` / `scatterType:"line"`, `setMinX/Y:0`, `setMaxX/Y:1`, axis titles, `showLoessFit:false`, `showTransition:false`, and one reference line under `decorations.line`.

## 5. Per-builder behaviour — verified against the emitted spec

- **5.1 `cx_roc`** — per-threshold `fpr = fp/N`, `tpr = tp/P`, point ids `t0..tk`; AUC by trapezoid rule; title `"ROC curve (AUC = %.3f)"`; Chance line `{x:0,y:0,x2:1,y2:1,type:"dashed",color:"#999999",width:1,label:"Chance"}`; smps `["FPR","TPR"]`, first point `[0,0]`, last `[1,1]`; axis titles "False positive rate" / "True positive rate".
- **5.2 `cx_pr`** — `recall = tp/P`, `precision = tp/(tp+fp)` (1.0 when tp+fp = 0), first point `[0,1]`; AP = Σ (recall_i − recall_{i−1}) · precision_i; title `"Precision-Recall (AP = %.3f)"`; dashed "No skill" line at `y = P/(P+N)`; smps `["Recall","Precision"]`.
- **5.3 `cx_confusion`** — default labels = sorted union of truth & pred by `str(v)`; L×L integer count matrix (dict counting, O(n)), rows actual / cols predicted; values absent from an explicit `labels` list are dropped (documented); row names `"Actual <v>"`, col names `"Pred <v>"`; `heatmapCellText` with one `{"variable","sample","text"}` entry per cell (L²); `Heatmap`, `varTitle:"Actual"`, `smpTitle:"Predicted"`, `heatmapCellBox:true`, `showTransition:false`, title "Confusion matrix".
- **5.4 `cx_calibration`** — `bins` equal-width bins via `idx = min(bins-1, max(0, int(p*bins)))`; per non-empty bin `[mp, of]` with id `b<k>`; ECE = Σ (cnt_k/N) · |mp_k − of_k|; title `"Calibration (ECE = %.3f)"`; dashed "Perfect" diagonal; smps `["Predicted","Observed"]`; axis titles "Mean predicted probability" / "Observed frequency".
- **5.5 `cx_learning_curve`** — two series over `str(size)`; vars `["Training score","Validation score"]`; `Line`, `smpTitle:"Training set size"`, `yAxisTitle:"Score"`, `showLegend:true`, `showTransition:false`, title "Learning curve".
- **5.6 `cx_importance`** — single descending sort, first `top` kept; `Bar` horizontal, `smpTitle:"Feature"`, `xAxisTitle:"Importance"`, `showLegend:false`, `showTransition:false`, title "Feature importance"; data `{"y":{"vars":["Importance"],...}}`.
- **5.7 `cx_shap`** — DataFrame or 2-D list inputs; `features` default = DataFrame columns else `f0..`; features ordered by descending mean absolute SHAP, first `top` kept; long-form ids `p<f>_<s>` with `<f>` the **original feature index**; `Dotplot` horizontal, `xAxis:["SHAP value"]`, `groupingFactors:["Feature"]`, `colorBy:"Feature value"`, `colorSpectrum` default `["#2166ac","#f7f7f7","#b2182b"]` popped before the `**config` merge (caller-overridable, documented), `jitter:true`, `xAxisTitle:"SHAP value (impact on model output)"`, `showLegend:true`, `showTransition:false`, title "SHAP summary"; data exactly as §5.7.

## 6. Runtime warning — implemented to spec

- Trigger: caller-set `js_url` differing from the package default, with a parseable version < 73.8.0 (covers both pinning paths — `set_js_library_url` and `set_cdn_edition`, since `js_library_url()` reflects both).
- Mechanism: the `canvasxpress-python` logger via `canvasxpress.util.cx_logger.get_logger()`, same module-constant + `_logger.warning` pattern as the existing deprecation warnings.
- Message: exactly the §6 text, with the parsed edition substituted.
- Deduplication: module-level set — one warning per distinct URL.
- Silent cases: the default URL, unversioned/unparseable URLs, pinned editions ≥ 73.8.0; the builders never override the caller's URL.

## 7. Acceptance tests — all pass

`tests/unit/test_eval.py` (16 tests) contains every §7 oracle assertion — `AUC = 0.750` with first `[0,0]` / last `[1,1]` / smps `["FPR","TPR"]`; `AP = 0.833` with smps `["Recall","Precision"]`; confusion vars `["Actual a","Actual b"]` / matrix `[[2,1],[0,2]]` / 4 cell texts / Heatmap; calibration Scatter2D / "ECE =" / smps `["Predicted","Observed"]` / exactly one reference line; learning-curve vars and smps `["10","50","100"]`; importance top=3 → `["bmi","bp","age"]` / `[[0.5,0.3,0.1]]` horizontal; SHAP Dotplot / `groupingFactors==["Feature"]` / `colorBy=="Feature value"` / 9 points / `x` keys — plus all §7 additional tests: explicit-`labels` dropping, `_positive_label` precedence (explicit arg; candidate-list order), `title`/`colorSpectrum` overrides and `render_to` pass-through, and the `caplog` warning tests (warns for pinned 73.7.0; does not warn for pinned 73.8.0, 75.9.0, or the default; one warning per distinct URL). One implementation note: the oracle's `render_to="roc-id"` asserts against the sanitized ID `roc1`, because `render_to` strips hyphens per the package's existing ID rules (a pre-existing behaviour of `CanvasXpress`, not of `eval.py`).

## 8. Engine requirement — implemented on the verified basis

Documented minimum **73.8.0** (the stale "73.9, not yet released" is not used anywhere). Graceful-but-wrong degradation on older engines is documented as the debug signal alongside the §6 warning; the absence of a public engine version API (version readable only from the `<script src>` URL) is stated in the module docstring, the shipped skill, and the PR description.

## 9. Deliverables — all present

1. **`canvasxpress/eval.py`** — with per-builder docstrings (parameters, `**config` merge semantics, the §5 documented behaviours) and the §8 engine note in the module docstring.
2. **`tests/unit/test_eval.py`** — covers §7.
3. **`ARCHITECTURE.md`** — `eval.py` row in the package map (and a matching entry-point row).
4. **Shipped skill** — `canvasxpress/agent_skills/canvasxpress_charts/eval_skill.md` with usage examples for all seven builders using the §7 oracle sample data, the §8 engine requirement stated prominently, and a debug section (runtime warning, script-URL inspection, known-good pinned URL example: 75.9.0 on cdnjs); registered in `CHART_SKILLS` and the `SKILL.md` sub-skill table (plus trigger keywords), and verified installed into all three agent skill directories.
5. **Release note** — module docstring (engine-requirement section), the new skill, a README "What's New" entry with example code, and the PR #220 description.
6. **Quality gates — all pass**: `ruff check` clean, `black --check` clean (Black-style formatting, py38 target), `vermin` minimum 3.8, full unit suite 691 passed, `invoke test` 692 passed with **98.18 %** coverage against the 50 % gate; visual spot-check of all seven builders at 73.8.0 and 75.9.0.
7. **Pull request** — PR #220 targeting `develop`, with no AI/agent attribution in the commit message or the PR description.

## Deviations

None. The implementation matches Spec v2 in every section.
