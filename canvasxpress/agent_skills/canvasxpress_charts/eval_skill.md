---
title: "Model-Evaluation Plot Builder Skill"
description: "Generate CanvasXpress model-evaluation charts with the canvasxpress.eval builders: ROC curves, precision-recall curves, confusion matrices, calibration curves, learning curves, feature-importance charts, and SHAP summary beeswarms from DataFrames."
---

# Model-Evaluation Plot Builder Skill

## Overview
`canvasxpress.eval` provides seven DataFrame-first convenience builders that turn a classifier's outputs (truth labels, scores, predictions, importances, or SHAP values) into CanvasXpress charts. The sweep and summary statistics — ROC/PR sweep, AUC, average precision, calibration bins and ECE, confusion counts, and mean absolute SHAP — are computed in pure Python (no numpy or scikit-learn dependency), so the builders work with plain DataFrames and match the JavaScript engine's `rocConfig` / `prConfig` / `confusionConfig` / `calibrationConfig` / `learningCurveConfig` / `importanceConfig` / `shapConfig` builders and the R `cx_*` functions.

Each builder returns a ready-to-render `CanvasXpress` object; pass it to `graph()` (or display it directly in a notebook) exactly like any other chart.

## Engine Requirement
The configurations these builders emit require a CanvasXpress for JavaScript engine of version **73.8.0 or later**. On an older edition the charts degrade gracefully but render incorrectly (for example, an ROC curve appears as a plain scatter of its points). When a chart is built against a caller-pinned library URL (`CanvasXpress.set_js_library_url(...)` or `CanvasXpress.set_cdn_edition(...)`) that specifies an edition older than 73.8.0, a `WARNING` is logged on the `canvasxpress-python` logger (once per distinct URL). The package default (unversioned latest) never triggers the warning, and the package never pins the engine itself.

## Builder Reference

| Builder | Plot | Data columns |
|---|---|---|
| `cx_roc(data, truth, score, ...)` | ROC curve (FPR vs TPR), AUC in the title | truth labels, predicted scores/probabilities |
| `cx_pr(data, truth, score, ...)` | Precision-recall curve, average precision in the title | truth labels, predicted scores/probabilities |
| `cx_confusion(data, truth, pred, ...)` | Confusion-matrix heatmap with in-cell counts | truth labels, predicted labels |
| `cx_calibration(data, truth, prob, ...)` | Calibration (reliability) curve, ECE in the title | truth labels, predicted probabilities |
| `cx_learning_curve(data, size, train, val, ...)` | Training vs validation score over training set size | training-set size, training score, validation score |
| `cx_importance(data, feature, importance, ...)` | Horizontal feature-importance bar chart | feature name, importance value |
| `cx_shap(shap, values, ...)` | SHAP summary beeswarm, coloured by feature value | samples x features SHAP matrix, samples x features value matrix |

Common options on every builder: `positive` (ROC, PR, calibration — the positive class, resolved from the data when omitted), `title`, `render_to`, and any additional config keys via `**config` (merged over the computed defaults).

## Code Examples

### Example 1: ROC Curve
```python
import pandas as pd
from canvasxpress.eval import cx_roc
from canvasxpress.plot import graph

df = pd.DataFrame({"truth": [0, 0, 1, 1], "score": [0.1, 0.4, 0.35, 0.8]})
graph(cx_roc(df, "truth", "score"))   # title: "ROC curve (AUC = 0.750)"
```
The curve sweeps distinct thresholds in descending score order (ties collapsed) and plots false positive rate against true positive rate; a dashed "Chance" diagonal decorates the unit square. `cx_roc` raises `ValueError` when the truth labels do not contain both classes.

### Example 2: Precision-Recall Curve
```python
from canvasxpress.eval import cx_pr

graph(cx_pr(df, "truth", "score"))   # title: "Precision-Recall (AP = 0.833)"
```
The curve starts at [0, 1] and plots precision against recall; a dashed "No skill" line at the base rate decorates the unit square.

### Example 3: Confusion Matrix
```python
from canvasxpress.eval import cx_confusion

df = pd.DataFrame({"truth": ["a", "a", "b", "b", "a"], "pred": ["a", "b", "b", "b", "a"]})
graph(cx_confusion(df, "truth", "pred"))
```
Rows are actual values and columns are predicted values, with the count in each cell drawn on the heatmap. Omit `labels` for the sorted union of the observed values, or pass an explicit `labels` list (values absent from it are dropped from the matrix).

### Example 4: Calibration Curve
```python
from canvasxpress.eval import cx_calibration

df = pd.DataFrame({"truth": [0, 1, 1, 0, 1], "prob": [0.1, 0.4, 0.6, 0.8, 0.95]})
graph(cx_calibration(df, "truth", "prob", bins=10))   # title: "Calibration (ECE = x.xxx)"
```
Probabilities are bucketed into `bins` equal-width bins on [0, 1]; each non-empty bin plots its mean predicted probability against its observed positive frequency, and the expected calibration error appears in the title. A dashed "Perfect" diagonal decorates the unit square.

### Example 5: Learning Curve
```python
from canvasxpress.eval import cx_learning_curve

df = pd.DataFrame({
    "size": [10, 50, 100],
    "train": [0.70, 0.85, 0.90],
    "val": [0.60, 0.75, 0.82],
})
graph(cx_learning_curve(df, "size", "train", "val"))
```

### Example 6: Feature Importance
```python
from canvasxpress.eval import cx_importance

df = pd.DataFrame({
    "feature": ["age", "bmi", "bp", "sex"],
    "importance": [0.1, 0.5, 0.3, 0.05],
})
graph(cx_importance(df, "feature", "importance", top=3))
```
Features are sorted by importance (descending); the first `top` features are kept when `top` is given.

### Example 7: SHAP Summary Beeswarm
```python
from canvasxpress.eval import cx_shap

shap = pd.DataFrame(
    [[0.2, -0.1, 0.05], [-0.3, 0.4, -0.02], [0.1, 0.2, 0.15]],
    columns=["age", "bmi", "bp"],
)
values = pd.DataFrame([[55, 22, 120], [40, 30, 110], [60, 25, 130]], columns=["age", "bmi", "bp"])
graph(cx_shap(shap, values, top=3))
```
`shap` and `values` may be DataFrames or 2-D lists (samples x features); `features` defaults to the DataFrame columns. Features are ordered by descending mean absolute SHAP value, and points are coloured by feature value along a diverging spectrum (override with `colorSpectrum=[...]`).

## Rendering Notes
- In Jupyter, Dash, Shiny, and Streamlit pass the returned `CanvasXpress` object to `graph()`; in a notebook a bare builder result renders on its own.
- All config keys are plain built-in values (no typed config classes) and caller `**config` keys merge over the computed defaults, so any standard CanvasXpress config option can be applied.
- Keep the engine at its default (unversioned latest) or pin an edition of 73.8.0 or later, for example `CanvasXpress.set_cdn_edition("75.9.0")`.

## Debugging a Wrong-Looking Chart
If a chart built by these builders renders but looks wrong (for example, an ROC curve drawn as a plain scatter of its points, or a confusion matrix without in-cell counts), the engine being loaded is almost certainly older than 73.8.0: the builders emit stock graph types, so an older engine degrades gracefully but draws the raw data as an ordinary chart.

1. **Check the runtime warning.** A `WARNING` on the `canvasxpress-python` logger names the deficient pinned edition; it fires once per distinct URL for caller-pinned URLs older than 73.8.0.
2. **Inspect the loaded script's URL.** The engine has no public version API — the edition is readable only from the `src` attribute of the page's CanvasXpress `<script>` tag (a pinned cdnjs URL, for instance, carries the edition in its path).
3. **Use a known-good edition.** The default unversioned latest URL always works; a known-good pinned edition is 75.9.0: `CanvasXpress.set_cdn_edition("75.9.0")` (cdnjs: `https://cdnjs.cloudflare.com/ajax/libs/canvasXpress/75.9.0/canvasXpress.min.js`).
