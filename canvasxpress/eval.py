"""Model-evaluation plot builders for CanvasXpress.

DataFrame-first wrappers that turn a classifier's outputs (truth labels,
scores, predictions, importances, or SHAP values) into CanvasXpress charts,
one function per standard model-evaluation plot. Each builder emits the same
``{data, config}`` as the JavaScript engine builders (``CanvasXpress.rocConfig``,
``prConfig``, ``confusionConfig``, ``calibrationConfig``,
``learningCurveConfig``, ``importanceConfig``, ``shapConfig``) and the R
``cx_roc`` / ``cx_pr`` / ``cx_confusion`` / ``cx_calibration`` /
``cx_learning_curve`` / ``cx_importance`` / ``cx_shap`` functions, so the
charts render identically across the three paths.

The ROC/PR sweep, AUC, average precision, calibration bins and ECE, confusion
counts, and mean absolute SHAP are all computed here in pure Python (no
numpy/scikit-learn dependency). Each builder returns a
:class:`~canvasxpress.canvas.CanvasXpress` object.

JavaScript engine requirement
-----------------------------
The configurations emitted by these builders require a CanvasXpress for
JavaScript engine of version **73.8.0 or later** (verified against 73.8.0 and
the current latest edition). On an older edition the charts degrade
gracefully but render incorrectly: the builders use stock graph types, so the
engine draws the raw data as an ordinary chart (for example, an ROC curve
appears as a plain scatter of its ``t0``..``tk`` points, and a confusion
matrix shows no in-cell counts). To help catch this, every builder logs a
``WARNING`` on the ``canvasxpress-python`` logger whenever the chart is built
against a caller-pinned library URL (``CanvasXpress.set_js_library_url`` or
``CanvasXpress.set_cdn_edition``) that specifies an edition older than
73.8.0. The package default (unversioned latest) never triggers the warning,
and the package never pins the engine itself.

Example
-------
>>> import pandas as pd
>>> from canvasxpress.eval import cx_roc, cx_confusion
>>> df = pd.DataFrame({"truth": [0, 0, 1, 1], "score": [0.1, 0.4, 0.35, 0.8]})
>>> chart = cx_roc(df, "truth", "score")      # ROC curve, AUC in the title
>>> cm = cx_confusion(df.assign(pred=[0, 1, 1, 1]), "truth", "pred")
"""

import re
from typing import Any, Dict, List, Optional, Set, Tuple

from canvasxpress.canvas import _DEFAULT_JS_URL, CanvasXpress
from canvasxpress.util.cx_logger import get_logger

__all__ = [
    "cx_roc",
    "cx_pr",
    "cx_confusion",
    "cx_calibration",
    "cx_learning_curve",
    "cx_importance",
    "cx_shap",
]

_logger = get_logger()
"""The CanvasXpress for Python logger, identified as ``canvasxpress-python``."""

_MIN_ENGINE_VERSION: Tuple[int, int, int] = (73, 8, 0)
"""The minimum CanvasXpress for JavaScript engine edition required by the
configurations these builders emit."""

_ENGINE_VERSION_MINIMUM_MESSAGE: str = (
    "cx_* convenience functions require CanvasXpress for JavaScript version "
    "73.8.0 or later; your pinned js_url specifies {version}. The chart will "
    "render incorrectly (e.g. a plain scatter instead of the ROC curve). Use "
    "the default (latest) URL or pin an edition of 73.8.0 or later."
)
"""The warning logged when a chart is built against a pinned engine edition
older than :data:`_MIN_ENGINE_VERSION`."""

_ENGINE_VERSION_RE = re.compile(r"(\d+)\.(\d+)\.(\d+)")
"""Matches a three-component version number inside a library URL."""

_warned_js_urls: Set[str] = set()
"""Library URLs already warned about, so each distinct URL warns only once."""


def _parse_engine_version(url: str) -> Optional[Tuple[int, int, int]]:
    """Parses a three-component version number out of a library URL.

    Args:
        url: `str` A library URL, such as a pinned cdnjs path.

    Returns:
        `Optional[Tuple[int, int, int]]`: The (major, minor, patch) tuple, or
        None if the URL carries no parseable version (for example, the
        unversioned latest URL).
    """
    match = _ENGINE_VERSION_RE.search(url)
    if match is None:
        return None
    return tuple(int(component) for component in match.groups())  # novermin


def _warn_if_deficient_engine() -> None:
    """Warns when the configured library URL pins an engine older than the
    minimum required by these builders.

    Fires only when the caller has configured a URL that differs from the
    package default and a version can be parsed from it; the default
    (unversioned latest) and unparseable URLs are never judged. Each
    distinct URL warns only once.
    """
    url: str = CanvasXpress.js_library_url()
    if url == _DEFAULT_JS_URL:
        return
    version = _parse_engine_version(url)
    if version is None or version >= _MIN_ENGINE_VERSION:
        return
    if url in _warned_js_urls:
        return
    _warned_js_urls.add(url)
    _logger.warning(
        _ENGINE_VERSION_MINIMUM_MESSAGE.format(
            version=".".join(str(component) for component in version)
        )
    )


def _positive_label(truth: List[Any], positive: Optional[Any] = None) -> Any:
    """Resolves the positive class.

    The explicit ``positive`` argument wins; otherwise the first entry of the
    candidate list ``(1, "1", True, "true", "yes", "positive", "pos", "Y")``
    present in the truth values is used (candidate-list order, matching the
    engine's ``CanvasXpress.evalPositiveLabel``); otherwise the largest
    distinct truth value; otherwise 1.

    Args:
        truth: `List[Any]` The truth labels.
        positive: `Optional[Any]` An explicit positive class, if known.

    Returns:
        `Any`: The resolved positive class.
    """
    if positive is not None:
        return positive
    seen = list(dict.fromkeys(truth))
    for candidate in (1, "1", True, "true", "yes", "positive", "pos", "Y"):
        for value in seen:
            if value == candidate:
                return value
    return sorted(seen)[-1] if seen else 1


def _sweep(
    truth: List[Any], score: List[Any], positive: Any
) -> Optional[Tuple[List[int], List[int], int, int]]:
    """Runs a descending-score threshold sweep with ties collapsed.

    The (score, is-positive) pairs are sorted once, then walked in a single
    pass accumulating true and false positives at each distinct threshold.

    Args:
        truth: `List[Any]` The truth labels.
        score: `List[Any]` The predicted scores or probabilities.
        positive: `Any` The resolved positive class.

    Returns:
        `Optional[Tuple[List[int], List[int], int, int]]`: ``(tps, fps,
        total_pos, total_neg)`` where ``tps``/``fps`` are cumulative counts
        starting at ``[0]``, or None if either class is absent.
    """
    rows = sorted(
        zip((float(s) for s in score), (t == positive for t in truth)),
        key=lambda row: row[0],
        reverse=True,
    )
    total_pos = sum(1 for _, is_positive in rows if is_positive)
    total_neg = len(rows) - total_pos
    if total_pos == 0 or total_neg == 0:
        return None
    tps: List[int] = [0]
    fps: List[int] = [0]
    tp = 0
    fp = 0
    i = 0
    n = len(rows)
    while i < n:
        at = rows[i][0]
        while i < n and rows[i][0] == at:
            if rows[i][1]:
                tp += 1
            else:
                fp += 1
            i += 1
        tps.append(tp)
        fps.append(fp)
    return tps, fps, total_pos, total_neg


def _curve(
    render_to: Optional[str],
    x_name: str,
    y_name: str,
    ids: List[str],
    matrix: List[List[float]],
    title: str,
    x_title: str,
    y_title: str,
    decoration: Dict[str, Any],
    extra: Dict[str, Any],
) -> CanvasXpress:
    """Assembles a unit-square line chart from curve points.

    Args:
        render_to: `Optional[str]` The target element ID, if any.
        x_name: `str` The x sample name.
        y_name: `str` The y sample name.
        ids: `List[str]` One point ID per row of ``matrix``.
        matrix: `List[List[float]]` The [x, y] curve points.
        title: `str` The chart title.
        x_title: `str` The x axis title.
        y_title: `str` The y axis title.
        decoration: `Dict[str, Any]` The single reference line.
        extra: `Dict[str, Any]` Caller-supplied config keys, merged last.

    Returns:
        `CanvasXpress`: The assembled chart.
    """
    data: Dict[str, Any] = {
        "y": {"vars": ids, "smps": [x_name, y_name], "data": matrix}
    }
    config: Dict[str, Any] = {
        "graphType": "Scatter2D",
        "scatterType": "line",
        "xAxis": [x_name],
        "yAxis": [y_name],
        "setMinX": 0,
        "setMaxX": 1,
        "setMinY": 0,
        "setMaxY": 1,
        "xAxisTitle": x_title,
        "yAxisTitle": y_title,
        "title": title,
        "showLoessFit": False,
        "showTransition": False,
        "decorations": {"line": [decoration]},
    }
    config.update(extra or {})
    return CanvasXpress(render_to=render_to, data=data, config=config)


def cx_roc(
    data: Any,
    truth: str,
    score: str,
    positive: Optional[Any] = None,
    title: Optional[str] = None,
    render_to: Optional[str] = None,
    **config: Any,
) -> CanvasXpress:
    """Builds an ROC curve from a DataFrame's truth and score columns.

    The curve sweeps distinct thresholds in descending score order (ties
    collapsed) and plots false positive rate against true positive rate; the
    area under the curve (trapezoid rule) appears in the title. A dashed
    "Chance" diagonal decorates the unit square.

    Args:
        data: `DataFrame` The source data.
        truth: `str` The truth-label column name.
        score: `str` The predicted-score column name.
        positive: `Optional[Any]` The positive class, if it cannot be
            resolved from the data (see ``_positive_label``).
        title: `Optional[str]` The chart title; defaults to
            ``"ROC curve (AUC = x.xxx)"``.
        render_to: `Optional[str]` The target element ID, if any.
        **config: Caller-supplied config keys, merged over the defaults
            (including the computed ``title`` and ``render_to``).

    Returns:
        `CanvasXpress`: The ROC curve chart.

    Raises:
        `ValueError`: If the truth labels do not contain both classes.
    """
    y_true = list(data[truth])
    y_score = list(data[score])
    positive = _positive_label(y_true, positive)
    swept = _sweep(y_true, y_score, positive)
    if swept is None:
        raise ValueError("cx_roc: truth must contain both classes")
    tps, fps, total_pos, total_neg = swept
    ids: List[str] = []
    matrix: List[List[float]] = []
    auc = 0.0
    prev_fpr = 0.0
    prev_tpr = 0.0
    for i, (tp, fp) in enumerate(zip(tps, fps)):
        fpr = fp / total_neg
        tpr = tp / total_pos
        ids.append(f"t{i}")
        matrix.append([fpr, tpr])
        auc += (fpr - prev_fpr) * (tpr + prev_tpr) / 2
        prev_fpr, prev_tpr = fpr, tpr
    title = title or f"ROC curve (AUC = {auc:.3f})"
    decoration = {
        "x": 0,
        "y": 0,
        "x2": 1,
        "y2": 1,
        "color": "#999999",
        "width": 1,
        "type": "dashed",
        "label": "Chance",
    }
    chart = _curve(
        render_to,
        "FPR",
        "TPR",
        ids,
        matrix,
        title,
        "False positive rate",
        "True positive rate",
        decoration,
        config,
    )
    _warn_if_deficient_engine()
    return chart


def cx_pr(
    data: Any,
    truth: str,
    score: str,
    positive: Optional[Any] = None,
    title: Optional[str] = None,
    render_to: Optional[str] = None,
    **config: Any,
) -> CanvasXpress:
    """Builds a precision-recall curve from a DataFrame's truth and score
    columns.

    The curve sweeps distinct thresholds in descending score order (ties
    collapsed) and plots precision against recall, starting at [0, 1]; the
    average precision appears in the title. A dashed "No skill" line at the
    base rate decorates the unit square.

    Args:
        data: `DataFrame` The source data.
        truth: `str` The truth-label column name.
        score: `str` The predicted-score column name.
        positive: `Optional[Any]` The positive class, if it cannot be
            resolved from the data (see ``_positive_label``).
        title: `Optional[str]` The chart title; defaults to
            ``"Precision-Recall (AP = x.xxx)"``.
        render_to: `Optional[str]` The target element ID, if any.
        **config: Caller-supplied config keys, merged over the defaults
            (including the computed ``title`` and ``render_to``).

    Returns:
        `CanvasXpress`: The precision-recall chart.

    Raises:
        `ValueError`: If the truth labels do not contain both classes.
    """
    y_true = list(data[truth])
    y_score = list(data[score])
    positive = _positive_label(y_true, positive)
    swept = _sweep(y_true, y_score, positive)
    if swept is None:
        raise ValueError("cx_pr: truth must contain both classes")
    tps, fps, total_pos, total_neg = swept
    ids: List[str] = ["t0"]
    matrix: List[List[float]] = [[0, 1]]
    ap = 0.0
    prev_recall = 0.0
    for i in range(1, len(tps)):
        tp = tps[i]
        fp = fps[i]
        recall = tp / total_pos
        precision = tp / (tp + fp) if (tp + fp) > 0 else 1.0
        ids.append(f"t{i}")
        matrix.append([recall, precision])
        ap += (recall - prev_recall) * precision
        prev_recall = recall
    title = title or f"Precision-Recall (AP = {ap:.3f})"
    baseline = total_pos / (total_pos + total_neg)
    decoration = {
        "x": 0,
        "y": baseline,
        "x2": 1,
        "y2": baseline,
        "color": "#999999",
        "width": 1,
        "type": "dashed",
        "label": "No skill",
    }
    chart = _curve(
        render_to,
        "Recall",
        "Precision",
        ids,
        matrix,
        title,
        "Recall",
        "Precision",
        decoration,
        config,
    )
    _warn_if_deficient_engine()
    return chart


def cx_confusion(
    data: Any,
    truth: str,
    pred: str,
    labels: Optional[List[Any]] = None,
    title: Optional[str] = None,
    render_to: Optional[str] = None,
    **config: Any,
) -> CanvasXpress:
    """Builds a confusion-matrix heatmap from a DataFrame's truth and
    prediction columns.

    Rows are actual values and columns are predicted values, with the count
    in each cell drawn on the heatmap (``heatmapCellText``). When ``labels``
    is omitted it defaults to the sorted union of the truth and prediction
    values (ordered by ``str(value)``); values absent from an explicit
    ``labels`` list are dropped from the matrix.

    Args:
        data: `DataFrame` The source data.
        truth: `str` The truth-label column name.
        pred: `str` The prediction-label column name.
        labels: `Optional[List[Any]]` The matrix labels; defaults to the
            sorted union of the observed values.
        title: `Optional[str]` The chart title; defaults to
            ``"Confusion matrix"``.
        render_to: `Optional[str]` The target element ID, if any.
        **config: Caller-supplied config keys, merged over the defaults
            (including the computed ``title`` and ``render_to``).

    Returns:
        `CanvasXpress`: The confusion-matrix chart.
    """
    y_true = list(data[truth])
    y_pred = list(data[pred])
    if labels is None:
        labels = sorted(set(y_true) | set(y_pred), key=lambda value: str(value))
    index = {str(value): i for i, value in enumerate(labels)}
    size = len(labels)
    matrix: List[List[int]] = [[0] * size for _ in labels]
    for t, p in zip(y_true, y_pred):
        row = index.get(str(t))
        col = index.get(str(p))
        if row is not None and col is not None:
            matrix[row][col] += 1
    row_names = [f"Actual {value}" for value in labels]
    col_names = [f"Pred {value}" for value in labels]
    cell_text = [
        {"variable": row_names[r], "sample": col_names[c], "text": str(matrix[r][c])}
        for r in range(size)
        for c in range(size)
    ]
    cfg: Dict[str, Any] = {
        "graphType": "Heatmap",
        "title": title or "Confusion matrix",
        "varTitle": "Actual",
        "smpTitle": "Predicted",
        "heatmapCellBox": True,
        "heatmapCellText": cell_text,
        "showTransition": False,
    }
    cfg.update(config)
    chart = CanvasXpress(
        render_to=render_to,
        data={"y": {"vars": row_names, "smps": col_names, "data": matrix}},
        config=cfg,
    )
    _warn_if_deficient_engine()
    return chart


def cx_calibration(
    data: Any,
    truth: str,
    prob: str,
    positive: Optional[Any] = None,
    bins: int = 10,
    title: Optional[str] = None,
    render_to: Optional[str] = None,
    **config: Any,
) -> CanvasXpress:
    """Builds a calibration (reliability) curve from a DataFrame's truth and
    probability columns.

    Predicted probabilities are bucketed into ``bins`` equal-width bins on
    [0, 1]; each non-empty bin plots its mean predicted probability against
    its observed positive frequency, and the expected calibration error (ECE)
    appears in the title. A dashed "Perfect" diagonal decorates the unit
    square.

    Args:
        data: `DataFrame` The source data.
        truth: `str` The truth-label column name.
        prob: `str` The predicted-probability column name.
        positive: `Optional[Any]` The positive class, if it cannot be
            resolved from the data (see ``_positive_label``).
        bins: `int` The number of equal-width bins; default 10.
        title: `Optional[str]` The chart title; defaults to
            ``"Calibration (ECE = x.xxx)"``.
        render_to: `Optional[str]` The target element ID, if any.
        **config: Caller-supplied config keys, merged over the defaults
            (including the computed ``title`` and ``render_to``).

    Returns:
        `CanvasXpress`: The calibration-curve chart.
    """
    y_true = list(data[truth])
    y_prob = [float(p) for p in data[prob]]
    positive = _positive_label(y_true, positive)
    sum_prob: List[float] = [0.0] * bins
    positives: List[int] = [0] * bins
    counts: List[int] = [0] * bins
    for t, p in zip(y_true, y_prob):
        idx = min(bins - 1, max(0, int(p * bins)))
        sum_prob[idx] += p
        counts[idx] += 1
        if t == positive:
            positives[idx] += 1
    ids: List[str] = []
    matrix: List[List[float]] = []
    ece = 0.0
    n = len(y_prob)
    for k in range(bins):
        if counts[k] == 0:
            continue
        mean_predicted = sum_prob[k] / counts[k]
        observed_freq = positives[k] / counts[k]
        ids.append(f"b{k}")
        matrix.append([mean_predicted, observed_freq])
        ece += (counts[k] / n) * abs(mean_predicted - observed_freq)
    title = title or f"Calibration (ECE = {ece:.3f})"
    decoration = {
        "x": 0,
        "y": 0,
        "x2": 1,
        "y2": 1,
        "color": "#999999",
        "width": 1,
        "type": "dashed",
        "label": "Perfect",
    }
    chart = _curve(
        render_to,
        "Predicted",
        "Observed",
        ids,
        matrix,
        title,
        "Mean predicted probability",
        "Observed frequency",
        decoration,
        config,
    )
    _warn_if_deficient_engine()
    return chart


def cx_learning_curve(
    data: Any,
    size: str,
    train: str,
    val: str,
    title: Optional[str] = None,
    render_to: Optional[str] = None,
    **config: Any,
) -> CanvasXpress:
    """Builds a learning curve (training vs validation score over training
    set size) from a DataFrame.

    Args:
        data: `DataFrame` The source data.
        size: `str` The training-set-size column name.
        train: `str` The training-score column name.
        val: `str` The validation-score column name.
        title: `Optional[str]` The chart title; defaults to
            ``"Learning curve"``.
        render_to: `Optional[str]` The target element ID, if any.
        **config: Caller-supplied config keys, merged over the defaults
            (including the computed ``title`` and ``render_to``).

    Returns:
        `CanvasXpress`: The learning-curve chart.
    """
    sizes = [str(s) for s in data[size]]
    train_row = [float(v) for v in data[train]]
    val_row = [float(v) for v in data[val]]
    cfg: Dict[str, Any] = {
        "graphType": "Line",
        "smpTitle": "Training set size",
        "yAxisTitle": "Score",
        "showLegend": True,
        "showTransition": False,
        "title": title or "Learning curve",
    }
    cfg.update(config)
    chart = CanvasXpress(
        render_to=render_to,
        data={
            "y": {
                "vars": ["Training score", "Validation score"],
                "smps": sizes,
                "data": [train_row, val_row],
            }
        },
        config=cfg,
    )
    _warn_if_deficient_engine()
    return chart


def cx_importance(
    data: Any,
    feature: str,
    importance: str,
    top: Optional[int] = None,
    title: Optional[str] = None,
    render_to: Optional[str] = None,
    **config: Any,
) -> CanvasXpress:
    """Builds a horizontal feature-importance bar chart from a DataFrame.

    Features are sorted by importance (descending); the first ``top``
    features are kept when ``top`` is given.

    Args:
        data: `DataFrame` The source data.
        feature: `str` The feature-name column name.
        importance: `str` The importance-value column name.
        top: `Optional[int]` The number of features to keep, if any.
        title: `Optional[str]` The chart title; defaults to
            ``"Feature importance"``.
        render_to: `Optional[str]` The target element ID, if any.
        **config: Caller-supplied config keys, merged over the defaults
            (including the computed ``title`` and ``render_to``).

    Returns:
        `CanvasXpress`: The feature-importance chart.
    """
    pairs = sorted(
        zip((str(f) for f in data[feature]), (float(v) for v in data[importance])),
        key=lambda pair: pair[1],
        reverse=True,
    )
    if top:
        pairs = pairs[:top]
    names = [pair[0] for pair in pairs]
    row = [pair[1] for pair in pairs]
    cfg: Dict[str, Any] = {
        "graphType": "Bar",
        "graphOrientation": "horizontal",
        "smpTitle": "Feature",
        "xAxisTitle": "Importance",
        "showLegend": False,
        "showTransition": False,
        "title": title or "Feature importance",
    }
    cfg.update(config)
    chart = CanvasXpress(
        render_to=render_to,
        data={"y": {"vars": ["Importance"], "smps": names, "data": [row]}},
        config=cfg,
    )
    _warn_if_deficient_engine()
    return chart


def cx_shap(
    shap: Any,
    values: Any,
    features: Optional[List[str]] = None,
    top: Optional[int] = None,
    title: Optional[str] = None,
    render_to: Optional[str] = None,
    **config: Any,
) -> CanvasXpress:
    """Builds a SHAP summary beeswarm from samples x features SHAP and
    feature-value matrices.

    ``shap`` and ``values`` may be DataFrames or 2-D lists; ``features``
    defaults to the DataFrame columns (else ``f0``..``f(n-1)``). Features are
    ordered by descending mean absolute SHAP value, and the first ``top``
    are kept when ``top`` is given. Each point is identified by
    ``p<f>_<s>`` where ``f`` is the feature's original index and ``s`` is the
    sample index; points are coloured by feature value along a diverging
    spectrum.

    Args:
        shap: `Union[DataFrame, List[List[Any]]]` The SHAP values
            (samples x features).
        values: `Union[DataFrame, List[List[Any]]]` The raw feature values
            (samples x features).
        features: `Optional[List[str]]` The feature names, if the inputs do
            not carry them.
        top: `Optional[int]` The number of features to keep, if any.
        title: `Optional[str]` The chart title; defaults to
            ``"SHAP summary"``.
        render_to: `Optional[str]` The target element ID, if any.
        **config: Caller-supplied config keys, merged over the defaults
            (including the computed ``title`` and ``render_to``).
            ``colorSpectrum`` is caller-overridable through this merge.

    Returns:
        `CanvasXpress`: The SHAP summary chart.
    """
    shap_rows = (
        shap.values.tolist() if hasattr(shap, "values") else [list(r) for r in shap]
    )
    value_rows = (
        values.values.tolist()
        if hasattr(values, "values")
        else [list(r) for r in values]
    )
    if features is None:
        features = (
            list(shap.columns)
            if hasattr(shap, "columns")
            else [f"f{i}" for i in range(len(shap_rows[0]))]
        )
    n = len(shap_rows)
    n_features = len(features)
    mean_abs = [
        sum(abs(float(shap_rows[s][f])) for s in range(n)) / (n or 1)
        for f in range(n_features)
    ]
    order = sorted(range(n_features), key=lambda f: mean_abs[f], reverse=True)
    if top:
        order = order[:top]
    ids: List[str] = []
    shap_row: List[float] = []
    feature_col: List[str] = []
    value_col: List[float] = []
    for f in order:
        for s in range(n):
            ids.append(f"p{f}_{s}")
            shap_row.append(float(shap_rows[s][f]))
            feature_col.append(str(features[f]))
            value_col.append(float(value_rows[s][f]))
    cfg: Dict[str, Any] = {
        "graphType": "Dotplot",
        "graphOrientation": "horizontal",
        "xAxis": ["SHAP value"],
        "groupingFactors": ["Feature"],
        "colorBy": "Feature value",
        "colorSpectrum": config.pop("colorSpectrum", ["#2166ac", "#f7f7f7", "#b2182b"]),
        "jitter": True,
        "xAxisTitle": "SHAP value (impact on model output)",
        "showLegend": True,
        "showTransition": False,
        "title": title or "SHAP summary",
    }
    cfg.update(config)
    chart = CanvasXpress(
        render_to=render_to,
        data={
            "y": {"vars": ["SHAP value"], "smps": ids, "data": [shap_row]},
            "x": {"Feature": feature_col, "Feature value": value_col},
        },
        config=cfg,
    )
    _warn_if_deficient_engine()
    return chart
