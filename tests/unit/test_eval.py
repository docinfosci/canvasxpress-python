"""Unit tests for the model-evaluation plot builders (canvasxpress.eval)."""

import json
import logging

import pandas as pd
import pytest

from canvasxpress import eval as cx_eval
from canvasxpress.canvas import CanvasXpress
from canvasxpress.eval import (
    _positive_label,
    cx_calibration,
    cx_confusion,
    cx_importance,
    cx_learning_curve,
    cx_pr,
    cx_roc,
    cx_shap,
)

_LOGGER_NAME = "canvasxpress-python"
"""The name identifying the CanvasXpress for Python logger."""

_OLD_ENGINE_PIN = (
    "https://cdnjs.cloudflare.com/ajax/libs/canvasXpress/73.7.0/canvasXPress.min.js"
)
"""A pinned library URL specifying an engine older than 73.8.0."""


@pytest.fixture(autouse=True)
def _clean_engine_url_state():
    """Resets the library URL class state and the per-URL warning cache
    around each test, so the global state one test sets never leaks into the
    next."""
    CanvasXpress.set_js_library_url(None)
    CanvasXpress.set_cdn_edition(None)
    cx_eval._warned_js_urls.clear()
    yield
    CanvasXpress.set_js_library_url(None)
    CanvasXpress.set_cdn_edition(None)


def _config(chart):
    return json.loads(str(chart.config))


def _data(chart):
    return json.loads(str(chart.data))


# Reference case: sklearn roc_auc_score([0,0,1,1],[0.1,0.4,0.35,0.8]) == 0.75
# and average_precision_score(...) == 0.8333.
_DF = pd.DataFrame({"truth": [0, 0, 1, 1], "score": [0.1, 0.4, 0.35, 0.8]})


def test_cx_roc_auc_and_axes():
    cfg = _config(cx_roc(_DF, "truth", "score", positive=1))
    assert cfg["graphType"] == "Scatter2D"
    assert cfg["scatterType"] == "line"
    assert "AUC = 0.750" in cfg["title"]
    data = _data(cx_roc(_DF, "truth", "score", positive=1))
    assert data["y"]["smps"] == ["FPR", "TPR"]
    assert data["y"]["data"][0] == [0, 0]
    assert data["y"]["data"][-1] == [1, 1]


def test_cx_pr_average_precision():
    cfg = _config(cx_pr(_DF, "truth", "score", positive=1))
    assert "AP = 0.833" in cfg["title"]
    assert _data(cx_pr(_DF, "truth", "score", positive=1))["y"]["smps"] == [
        "Recall",
        "Precision",
    ]


def test_cx_confusion_counts():
    df = pd.DataFrame({"t": ["a", "a", "b", "b", "a"], "p": ["a", "b", "b", "b", "a"]})
    chart = cx_confusion(df, "t", "p")
    cfg, data = _config(chart), _data(chart)
    assert cfg["graphType"] == "Heatmap"
    assert data["y"]["vars"] == ["Actual a", "Actual b"]
    assert data["y"]["data"] == [[2, 1], [0, 2]]
    assert len(cfg["heatmapCellText"]) == 4


def test_cx_calibration_bins_and_diagonal():
    p = [i / 100 for i in range(100)]
    y = [1 if (i * 7 % 10) / 10 < pp else 0 for i, pp in enumerate(p)]
    chart = cx_calibration(pd.DataFrame({"t": y, "p": p}), "t", "p", positive=1, bins=5)
    cfg, data = _config(chart), _data(chart)
    assert cfg["graphType"] == "Scatter2D"
    assert "ECE =" in cfg["title"]
    assert data["y"]["smps"] == ["Predicted", "Observed"]
    assert len(cfg["decorations"]["line"]) == 1


def test_cx_learning_curve_two_series():
    df = pd.DataFrame(
        {"s": [10, 50, 100], "tr": [0.7, 0.85, 0.9], "va": [0.6, 0.75, 0.82]}
    )
    data = _data(cx_learning_curve(df, "s", "tr", "va"))
    assert data["y"]["vars"] == ["Training score", "Validation score"]
    assert data["y"]["smps"] == ["10", "50", "100"]


def test_cx_importance_sorted_and_horizontal():
    df = pd.DataFrame({"f": ["age", "bmi", "bp", "sex"], "i": [0.1, 0.5, 0.3, 0.05]})
    chart = cx_importance(df, "f", "i", top=3)
    cfg, data = _config(chart), _data(chart)
    assert cfg["graphOrientation"] == "horizontal"
    assert data["y"]["smps"] == ["bmi", "bp", "age"]
    assert data["y"]["data"][0] == [0.5, 0.3, 0.1]


def test_cx_shap_beeswarm():
    shap = pd.DataFrame(
        [[0.2, -0.1, 0.05], [-0.3, 0.4, -0.02], [0.1, 0.2, 0.15]],
        columns=["age", "bmi", "bp"],
    )
    vals = pd.DataFrame(
        [[55, 22, 120], [40, 30, 110], [60, 25, 130]],
        columns=["age", "bmi", "bp"],
    )
    chart = cx_shap(shap, vals)
    cfg, data = _config(chart), _data(chart)
    assert cfg["graphType"] == "Dotplot"
    assert cfg["groupingFactors"] == ["Feature"]
    assert cfg["colorBy"] == "Feature value"
    assert len(data["y"]["data"][0]) == 9  # 3 samples x 3 features
    assert set(["Feature", "Feature value"]).issubset(data["x"].keys())


def test_cx_roc_requires_both_classes():
    with pytest.raises(ValueError):
        cx_roc(pd.DataFrame({"truth": [1, 1], "score": [0.2, 0.8]}), "truth", "score")


def test_cx_confusion_drops_values_absent_from_explicit_labels():
    df = pd.DataFrame({"t": ["a", "b", "c"], "p": ["a", "b", "c"]})
    chart = cx_confusion(df, "t", "p", labels=["a"])
    cfg, data = _config(chart), _data(chart)
    assert data["y"]["vars"] == ["Actual a"]
    assert data["y"]["data"] == [[1]]
    assert len(cfg["heatmapCellText"]) == 1


def test_positive_label_explicit_arg_wins():
    assert _positive_label([0, 1], positive=0) == 0


def test_positive_label_candidate_list_order():
    # A 1 in the data wins over an earlier-seen candidate, because the
    # candidate list (not first-seen order) is the precedence.
    assert _positive_label(["yes", 1, 0]) == 1
    # No candidate present: the largest distinct value.
    assert _positive_label(["cat", "dog"]) == "dog"


def test_cx_roc_title_and_render_to_overrides():
    chart = cx_roc(_DF, "truth", "score", positive=1, title="My ROC", render_to="roc1")
    assert _config(chart)["title"] == "My ROC"
    assert chart.render_to == "roc1"


def test_cx_shap_color_spectrum_override():
    shap = pd.DataFrame([[0.2, -0.1]], columns=["a", "b"])
    vals = pd.DataFrame([[1, 2]], columns=["a", "b"])
    chart = cx_shap(shap, vals, colorSpectrum=["#ffffff"])
    assert _config(chart)["colorSpectrum"] == ["#ffffff"]


def test_warns_once_for_pinned_old_engine(caplog):
    CanvasXpress.set_js_library_url(_OLD_ENGINE_PIN)
    with caplog.at_level(logging.WARNING, logger=_LOGGER_NAME):
        cx_roc(_DF, "truth", "score", positive=1)
        cx_roc(_DF, "truth", "score", positive=1)
    records = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert len(records) == 1  # one warning per distinct URL
    assert "73.8.0 or later" in records[0].getMessage()
    assert "73.7.0" in records[0].getMessage()


def test_warns_for_pinned_old_cdn_edition(caplog):
    CanvasXpress.set_cdn_edition("73.6.0")
    with caplog.at_level(logging.WARNING, logger=_LOGGER_NAME):
        cx_confusion(pd.DataFrame({"t": ["a", "b"], "p": ["a", "b"]}), "t", "p")
    records = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert len(records) == 1
    assert "73.6.0" in records[0].getMessage()


def test_no_warning_for_default_or_current_engine(caplog):
    for url in (
        None,  # package default (unversioned latest)
        "https://cdnjs.cloudflare.com/ajax/libs/canvasXpress/73.8.0/canvasXPress.min.js",
        "https://cdnjs.cloudflare.com/ajax/libs/canvasXpress/75.9.0/canvasXPress.min.js",
    ):
        CanvasXpress.set_js_library_url(url)
        with caplog.at_level(logging.WARNING, logger=_LOGGER_NAME):
            cx_pr(_DF, "truth", "score", positive=1)
    assert [r for r in caplog.records if r.levelno == logging.WARNING] == []
