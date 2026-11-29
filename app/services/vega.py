"""Pembuat spesifikasi grafik Vega/Vega-Lite bergaya Astryx. Fungsi murni (tanpa DB).

Warna dan huruf ditulis sebagai placeholder "token:--color-..." / "font:--font-..." dan diselesaikan di
peramban oleh static/charts.js (mengikuti mode terang/gelap). Tidak ada warna hex di sini.
"""
from __future__ import annotations

import math
from typing import Any

from ..copy import month_label, period_label

VL = "https://vega.github.io/schema/vega-lite/v6.json"
VEGA = "https://vega.github.io/schema/vega/v6.json"
SECONDARY = "token:--color-text-secondary"

BAND_COLORS = ["token:--color-data-red-3", "token:--color-data-orange-3", "token:--color-data-yellow-3",
               "token:--color-data-teal-3", "token:--color-data-shamrock-3"]
RADAR_COLORS = ["token:--color-data-categorical-blue", "token:--color-data-categorical-orange",
                "token:--color-data-categorical-purple", "token:--color-data-categorical-green",
                "token:--color-data-categorical-pink"]
ROLE_LABEL = {"manager": "Atasan", "peer": "Rekan", "self": "Diri sendiri", "report": "Bawahan"}


def _axis_top(values: list[float], scale: tuple[float, float] | None) -> tuple[float, float]:
    if scale:
        return float(scale[0]), float(scale[1])
    top = max(values or [5.0])
    if top <= 5 and values and min(values) >= 1:
        return 1.0, 5.0  # skala 1-5: sumbu mulai dari 1 supaya perbedaan kecil tetap terlihat
    return 0.0, (5.0 if top <= 5 else (10.0 if top <= 10 else (100.0 if top <= 100 else float(math.ceil(top)))))


def trend_line(series: list[dict], *, target: float | None = None, scale: tuple[float, float] | None = None) -> dict | None:
    """Garis tren per indikator lintas periode. series: [{label, points: [(periode, nilai|None)]}]."""
    rows = []
    for s in series:
        for i, (period, value) in enumerate(s["points"]):
            if value is not None:
                rows.append({"periode": period_label(period), "urut": i, "indikator": s["label"], "nilai": round(float(value), 2)})
    if not rows:
        return None
    lo, hi = _axis_top([r["nilai"] for r in rows], scale)
    periods = {r["periode"] for r in rows}
    tooltip = [{"field": "indikator", "title": "Indikator"}, {"field": "periode", "title": "Periode"},
               {"field": "nilai", "title": "Nilai", "format": ".1f"}]
    base = {
        "x": {"field": "periode", "type": "ordinal", "sort": {"field": "urut"}, "axis": {"labelAngle": 0}},
        "y": {"field": "nilai", "type": "quantitative", "scale": {"domain": [lo, hi]}},
        "color": {"field": "indikator", "type": "nominal"},
        "tooltip": tooltip,
    }
    layers: list[dict] = []
    if len(periods) > 1:
        layers.append({"mark": {"type": "line"}, "encoding": {**base, "strokeDash": {"field": "indikator", "type": "nominal", "legend": None}}})
    layers.append({"mark": {"type": "point", "filled": True, "size": 70}, "encoding": base})
    if target is not None:
        layers.append({"mark": {"type": "rule", "strokeDash": [4, 4], "color": SECONDARY},
                       "encoding": {"y": {"datum": float(target)}}})
        layers.append({"mark": {"type": "text", "align": "left", "dx": 4, "dy": -6, "color": SECONDARY, "text": "Standar"},
                       "encoding": {"y": {"datum": float(target)}, "x": {"value": 0}}})
    return {"$schema": VL, "width": "container", "height": 260, "autosize": {"type": "fit", "contains": "padding"},
            "data": {"values": rows}, "layer": layers}


def radar(table: list[dict], cycles: list[str]) -> dict | None:
    """Radar nilai rata-rata per kompetensi, satu bentuk per periode (disetarakan ke skala 0-5)."""
    if len(table) < 3 or not cycles:
        return None
    rows = []
    for row in table:
        smax = float(row.get("scale_max") or 5.0)
        for period, value in row["points"]:
            if value is not None:
                rows.append({"key": row["indicator"], "value": round(float(value) / smax * 5, 3),
                             "asli": round(float(value), 2), "category": period_label(period)})
    if not rows:
        return None
    colors = [RADAR_COLORS[i % len(RADAR_COLORS)] for i in range(len(cycles))]
    return {
        "$schema": VEGA, "width": 360, "height": 360, "padding": {"left": 140, "right": 140, "top": 40, "bottom": 70}, "autosize": {"type": "none", "contains": "content"},
        "signals": [{"name": "radius", "update": "width / 2"}],
        "data": [
            {"name": "table", "values": rows},
            {"name": "keys", "source": "table", "transform": [{"type": "aggregate", "groupby": ["key"]}]},
            {"name": "levels", "values": [{"v": 1}, {"v": 2}, {"v": 3}, {"v": 4}, {"v": 5}]},
        ],
        "scales": [
            {"name": "angular", "type": "point", "range": {"signal": "[-PI, PI]"}, "padding": 0.5, "domain": {"data": "table", "field": "key"}},
            {"name": "radial", "type": "linear", "range": {"signal": "[0, radius]"}, "zero": True, "nice": False, "domain": [0, 5]},
            {"name": "color", "type": "ordinal", "domain": [period_label(c) for c in cycles], "range": colors},
        ],
        "encode": {"enter": {"x": {"signal": "radius"}, "y": {"signal": "radius"}}},
        "legends": [{"fill": "color", "orient": "bottom", "direction": "horizontal",
                     "labelColor": SECONDARY, "labelFont": "font:--font-family-body"}],
        "marks": [
            {"type": "symbol", "from": {"data": "levels"}, "zindex": 0,
             "encode": {"enter": {"x": {"value": 0}, "y": {"value": 0}, "shape": {"value": "circle"},
                                  "size": {"signal": "pow(2 * scale('radial', datum.v), 2)"},
                                  "fill": {"value": "transparent"}, "stroke": {"value": "token:--color-border"}, "strokeWidth": {"value": 1}}}},
            {"type": "rule", "from": {"data": "keys"}, "zindex": 0,
             "encode": {"enter": {"x": {"value": 0}, "y": {"value": 0},
                                  "x2": {"signal": "radius * cos(scale('angular', datum.key))"},
                                  "y2": {"signal": "radius * sin(scale('angular', datum.key))"},
                                  "stroke": {"value": "token:--color-border"}, "strokeWidth": {"value": 1}}}},
            {"type": "group", "zindex": 1, "from": {"facet": {"data": "table", "name": "facet", "groupby": ["category"]}},
             "marks": [
                 {"type": "line", "from": {"data": "facet"},
                  "encode": {"enter": {"interpolate": {"value": "linear-closed"},
                                       "x": {"signal": "scale('radial', datum.value) * cos(scale('angular', datum.key))"},
                                       "y": {"signal": "scale('radial', datum.value) * sin(scale('angular', datum.key))"},
                                       "stroke": {"scale": "color", "field": "category"}, "strokeWidth": {"value": 2},
                                       "fill": {"scale": "color", "field": "category"}, "fillOpacity": {"value": 0.12}}}},
                 {"type": "symbol", "from": {"data": "facet"},
                  "encode": {"enter": {"x": {"signal": "scale('radial', datum.value) * cos(scale('angular', datum.key))"},
                                       "y": {"signal": "scale('radial', datum.value) * sin(scale('angular', datum.key))"},
                                       "size": {"value": 48}, "fill": {"scale": "color", "field": "category"},
                                       "stroke": {"value": "token:--color-background-card"}, "strokeWidth": {"value": 1.5},
                                       "tooltip": {"signal": "{'Periode': datum.category, 'Indikator': datum.key, 'Nilai': format(datum.asli, '.1f')}"}}}},
             ]},
            {"type": "text", "from": {"data": "keys"}, "zindex": 2,
             "encode": {"enter": {"x": {"signal": "(radius + 10) * cos(scale('angular', datum.key))"},
                                  "y": {"signal": "(radius + 10) * sin(scale('angular', datum.key))"},
                                  "text": {"field": "key"},
                                  "align": [{"test": "abs(scale('angular', datum.key)) > PI / 2", "value": "right"}, {"value": "left"}],
                                  "baseline": [{"test": "scale('angular', datum.key) > 0", "value": "top"},
                                               {"test": "scale('angular', datum.key) == 0", "value": "middle"}, {"value": "bottom"}],
                                  "fill": {"value": "token:--color-text-primary"}, "font": {"value": "font:--font-family-body"},
                                  "fontSize": {"value": 12}, "limit": {"value": 120}}}},
        ],
    }


def distribution(bands: dict[str, int]) -> dict | None:
    """Sebaran nilai karyawan per pita (batang horizontal, warna merah ke hijau)."""
    rows = [{"pita": label, "jumlah": int(n)} for label, n in bands.items()]
    if not rows or sum(r["jumlah"] for r in rows) == 0:
        return None
    labels = [r["pita"] for r in rows]
    enc = {"y": {"field": "pita", "type": "ordinal", "sort": None, "axis": {"title": None}}}
    return {"$schema": VL, "width": "container", "height": 200, "autosize": {"type": "fit", "contains": "padding"},
            "data": {"values": rows},
            "layer": [
                {"mark": {"type": "bar", "cornerRadiusEnd": 4},
                 "encoding": {**enc, "x": {"field": "jumlah", "type": "quantitative", "axis": {"tickMinStep": 1, "format": "d"}},
                              "color": {"field": "pita", "type": "nominal", "scale": {"domain": labels, "range": BAND_COLORS[: len(labels)]}, "legend": None},
                              "tooltip": [{"field": "pita", "title": "Rentang nilai"}, {"field": "jumlah", "title": "Orang"}]}},
                {"mark": {"type": "text", "align": "left", "dx": 4, "color": "token:--color-text-primary"},
                 "encoding": {**enc, "x": {"field": "jumlah", "type": "quantitative"}, "text": {"field": "jumlah", "type": "quantitative"}}},
            ]}


def stacked_share(sentiment: dict[str, dict[str, int]]) -> dict | None:
    """Nada umpan balik per peran penilai, batang bertumpuk 100%."""
    rows = []
    for role, d in sentiment.items():
        for tone in ("positif", "netral", "perlu perhatian"):
            rows.append({"peran": ROLE_LABEL.get(role, role), "nada": tone.capitalize(), "jumlah": int(d.get(tone, 0))})
    if not rows or sum(r["jumlah"] for r in rows) == 0:
        return None
    return {"$schema": VL, "width": "container", "height": max(120, 44 * len(sentiment) + 60),
            "autosize": {"type": "fit", "contains": "padding"}, "data": {"values": rows},
            "mark": {"type": "bar"},
            "encoding": {
                "y": {"field": "peran", "type": "nominal", "sort": None, "axis": {"title": None}},
                "x": {"field": "jumlah", "type": "quantitative", "stack": "normalize", "axis": {"format": ".0%"}},
                "color": {"field": "nada", "type": "nominal",
                          "scale": {"domain": ["Positif", "Netral", "Perlu perhatian"],
                                    "range": ["token:--color-data-shamrock-3", "token:--color-data-gray-3", "token:--color-data-orange-3"]}},
                "tooltip": [{"field": "peran", "title": "Peran"}, {"field": "nada", "title": "Nada"}, {"field": "jumlah", "title": "Umpan balik"}],
            }}


def cumulative(monthly: list[dict]) -> dict | None:
    """Penyelesaian aktivitas terverifikasi per bulan (persen kumulatif)."""
    rows = [{"bulan": month_label(m["label"]), "urut": i, "persen": round(float(m["percent"]), 1)} for i, m in enumerate(monthly) if m.get("percent") is not None]
    if not rows:
        return None
    x = {"field": "bulan", "type": "ordinal", "sort": {"field": "urut"}, "axis": {"labelAngle": -40}}
    y = {"field": "persen", "type": "quantitative", "scale": {"domain": [0, 100]}, "axis": {"format": "d", "labelExpr": "datum.label + '%'"}}
    return {"$schema": VL, "width": "container", "height": 240, "autosize": {"type": "fit", "contains": "padding"},
            "data": {"values": rows},
            "layer": [
                {"mark": {"type": "area", "line": True, "opacity": 0.25, "color": "token:--color-data-categorical-blue"}, "encoding": {"x": x, "y": y}},
                {"mark": {"type": "point", "filled": True, "color": "token:--color-data-categorical-blue", "size": 70},
                 "encoding": {"x": x, "y": y, "tooltip": [{"field": "bulan", "title": "Bulan"}, {"field": "persen", "title": "Selesai terverifikasi (%)", "format": ".0f"}]}},
                {"mark": {"type": "rule", "strokeDash": [4, 4], "color": SECONDARY}, "encoding": {"y": {"datum": 100}}},
            ]}


def bullet(value: float | None, target: float | None, lo: float, hi: float) -> dict | None:
    """Grafik mini satu indikator: nilai dibanding standar di dalam skalanya."""
    if value is None:
        return None
    below = target is not None and value < target
    x_scale = {"domain": [lo, hi], "nice": False}
    layers: list[dict[str, Any]] = [
        {"data": {"values": [{"a": lo, "b": hi}]}, "mark": {"type": "bar", "height": 14, "color": "token:--color-background-muted", "cornerRadius": 3},
         "encoding": {"x": {"field": "a", "type": "quantitative", "scale": x_scale, "axis": None}, "x2": {"field": "b"}}},
        {"data": {"values": [{"a": lo, "b": round(float(value), 2), "Nilai": round(float(value), 1), "Standar": target}]},
         "mark": {"type": "bar", "height": 14, "cornerRadius": 3,
                  "color": "token:--color-data-orange-3" if below else "token:--color-data-blue-3"},
         "encoding": {"x": {"field": "a", "type": "quantitative", "scale": x_scale, "axis": None}, "x2": {"field": "b"},
                      "tooltip": [{"field": "Nilai", "type": "quantitative", "format": ".1f"}] + ([{"field": "Standar", "type": "quantitative", "format": ".1f"}] if target is not None else [])}},
    ]
    if target is not None:
        layers.append({"data": {"values": [{"t": float(target)}]}, "mark": {"type": "tick", "thickness": 2, "size": 22, "color": "token:--color-text-primary"},
                       "encoding": {"x": {"field": "t", "type": "quantitative", "scale": x_scale, "axis": None}}})
    return {"$schema": VL, "width": 160, "height": 26, "padding": 2, "autosize": {"type": "fit", "contains": "padding"},
            "config": {"view": {"stroke": None}}, "layer": layers}
