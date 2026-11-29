"""Spesifikasi grafik Vega/Vega-Lite: skema, label periode ramah, tanpa hex, kasus tepi."""
from __future__ import annotations

import json
import re

import pytest

from app.services import vega

SERIES = [{"label": "Komunikasi klien", "points": [("2026-H1", 3.0), ("2026-H2", 3.5)]},
          {"label": "Disiplin", "points": [("2026-H1", 4.0), ("2026-H2", None)]}]
TABLE = [{"indicator": f"Kompetensi {i}", "scale_max": 5.0, "points": [("2026-H1", 3.0 + i / 4), ("2026-H2", 3.5)]} for i in range(4)]
BANDS = {"< 2": 0, "2–< 3": 1, "3–< 3,5": 2, "3,5–< 4": 3, "≥ 4": 4}
SENT = {"manager": {"positif": 3, "netral": 1, "perlu perhatian": 2}, "peer": {"positif": 4, "netral": 0, "perlu perhatian": 1}}
MONTHLY = [{"label": "Jul", "done": 1, "total": 4, "percent": 25.0}, {"label": "Agu", "done": 2, "total": 4, "percent": 50.0}]


def _specs():
    return {
        "trend": (vega.trend_line(SERIES, target=4.0), vega.VL),
        "radar": (vega.radar(TABLE, ["2026-H1", "2026-H2"]), vega.VEGA),
        "distribution": (vega.distribution(BANDS), vega.VL),
        "stacked": (vega.stacked_share(SENT), vega.VL),
        "cumulative": (vega.cumulative(MONTHLY), vega.VL),
        "bullet": (vega.bullet(3.0, 4.0, 1, 5), vega.VL),
    }


@pytest.mark.parametrize("name", list(_specs()))
def test_schema_friendly_periods_and_no_hex(name):
    spec, schema = _specs()[name]
    assert spec["$schema"] == schema
    text = json.dumps(spec, ensure_ascii=False)
    assert not re.search(r"\b20\d\d-[HQ][1-4]\b", text), "kode periode mentah masuk spesifikasi"
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", text), "warna hex dilarang; pakai token"
    assert "CDN" not in text


def test_period_labels_are_friendly():
    text = json.dumps(vega.trend_line(SERIES), ensure_ascii=False)
    assert "Semester 1 2026" in text and "Semester 2 2026" in text
    assert "Semester 1 2026" in json.dumps(vega.radar(TABLE, ["2026-H1"]), ensure_ascii=False)


def test_empty_and_edge_cases():
    assert vega.trend_line([]) is None
    assert vega.trend_line([{"label": "A", "points": [("2026-H1", None)]}]) is None
    assert vega.radar(TABLE[:2], ["2026-H1"]) is None, "radar butuh minimal 3 indikator"
    assert vega.radar(TABLE, []) is None
    assert vega.distribution({"a": 0, "b": 0}) is None
    assert vega.stacked_share({}) is None
    assert vega.cumulative([{"label": "Jul", "percent": None}]) is None
    assert vega.bullet(None, 4.0, 1, 5) is None


def test_single_period_has_points_only_and_target_layer_optional():
    one = vega.trend_line([{"label": "A", "points": [("2026-H1", 3.0)]}])
    assert [layer["mark"]["type"] for layer in one["layer"]] == ["point"]
    with_target = vega.trend_line(SERIES, target=4.0)
    assert any(layer["mark"]["type"] == "rule" for layer in with_target["layer"])
    assert not any(layer["mark"]["type"] == "rule" for layer in vega.trend_line(SERIES)["layer"])


def test_trend_axis_follows_scale():
    spec = vega.trend_line([{"label": "A", "points": [("2026-H1", 7.0), ("2026-H2", 8.0)]}])
    assert spec["layer"][0]["encoding"]["y"]["scale"]["domain"] == [0.0, 10.0]
    spec = vega.trend_line(SERIES, scale=(1, 5))
    assert spec["layer"][0]["encoding"]["y"]["scale"]["domain"] == [1.0, 5.0]


def test_radar_normalizes_to_five_and_keeps_original():
    spec = vega.radar([{"indicator": f"K{i}", "scale_max": 10.0, "points": [("2026-H1", 8.0)]} for i in range(3)], ["2026-H1"])
    row = spec["data"][0]["values"][0]
    assert row["value"] == 4.0 and row["asli"] == 8.0


def test_bullet_color_depends_on_target():
    below = vega.bullet(3.0, 4.0, 1, 5)["layer"][1]["mark"]["color"]
    ok = vega.bullet(4.5, 4.0, 1, 5)["layer"][1]["mark"]["color"]
    assert below != ok
    assert len(vega.bullet(3.0, None, 1, 5)["layer"]) == 2, "tanpa standar tidak ada tick"


def test_month_labels_friendly():
    from app.copy import month_label

    assert month_label("2026-07") == "Jul 2026" and month_label("x") == "x"
    spec = vega.cumulative([{"label": "2026-07", "percent": 25.0}])
    assert "Jul 2026" in json.dumps(spec)
