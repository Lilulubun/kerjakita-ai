"""Data grafik SVG gambar-tangan (tanpa dependensi baru, tanpa build step).

Fungsi murni: menerima angka, mengembalikan string koordinat/segmen yang
dirender template partial SVG. Warna lewat kelas CSS (token Astryx), bukan
nilai hardcode di sini.
"""
from __future__ import annotations

import math

from ..copy import period_label

SERIES_CLASSES = ["series-0", "series-1", "series-2", "series-3", "series-4"]


def line_chart(
    series: list[dict],
    width: int = 720,
    height: int = 260,
    ymin: float = 0.0,
    ymax: float | None = None,
) -> dict:
    """Grafik garis multi-seri.

    series: [{label, points: [(x_label, value|None), ...]}]. Semua seri memakai
    x_label yang sama dan terurut sama. Nilai None = titik hilang (garis putus).
    """
    labels = [x for x, _ in series[0]["points"]] if series else []
    if ymax is None:  # skala mengikuti data (minimal 5), supaya skala 1-10 atau 0-100 tidak terpotong
        top = max([v for s in series for _, v in s["points"] if v is not None] or [5.0])
        ymax = 5.0 if top <= 5 else (10.0 if top <= 10 else (100.0 if top <= 100 else math.ceil(top)))
    pad_l, pad_r, pad_t, pad_b = 36, 12, 12, 28
    inner_w = width - pad_l - pad_r
    inner_h = height - pad_t - pad_b
    n = max(len(labels) - 1, 1)

    def x(i: int) -> float:
        return pad_l + inner_w * i / n

    def y(v: float) -> float:
        return pad_t + inner_h * (1 - (v - ymin) / (ymax - ymin))

    out_series = []
    for idx, s in enumerate(series):
        pts = []
        for i, (_, v) in enumerate(s["points"]):
            if v is None:
                continue
            pts.append(f"{x(i):.1f},{y(v):.1f}")
        out_series.append(
            {
                "label": s["label"],
                "points": " ".join(pts),
                "class": SERIES_CLASSES[idx % len(SERIES_CLASSES)],
                "dots": [
                    {"cx": round(x(i), 1), "cy": round(y(v), 1), "label": period_label(labels[i])}
                    for i, (_, v) in enumerate(s["points"])
                    if v is not None
                ],
            }
        )
    ticks = [ymin, (ymin + ymax) / 2, ymax]
    return {
        "width": width,
        "height": height,
        "series": out_series,
        "x_labels": [{"x": round(x(i), 1), "label": period_label(lab)} for i, lab in enumerate(labels)],
        "y_ticks": [{"y": round(y(t), 1), "label": f"{t:g}"} for t in ticks],
        "x_axis_y": pad_t + inner_h,
    }


def radar_polygon(values: list[float], max_value: float, cx: float, cy: float, radius: float) -> str:
    """Satu poligon radar dari daftar nilai (searah jarum jam, mulai atas)."""
    pts = []
    n = len(values)
    for i, v in enumerate(values):
        angle = -math.pi / 2 + 2 * math.pi * i / n
        r = radius * (max(v, 0) / max_value) if max_value else 0
        pts.append(f"{cx + r * math.cos(angle):.1f},{cy + r * math.sin(angle):.1f}")
    return " ".join(pts)


def radar_axes(count: int, cx: float, cy: float, radius: float) -> list[dict]:
    """Sumbu + label radar. labels diisi template dari nama indikator."""
    axes = []
    for i in range(count):
        angle = -math.pi / 2 + 2 * math.pi * i / count
        axes.append(
            {
                "x2": round(cx + radius * math.cos(angle), 1),
                "y2": round(cy + radius * math.sin(angle), 1),
                "lx": round(cx + (radius + 16) * math.cos(angle), 1),
                "ly": round(cy + (radius + 16) * math.sin(angle), 1),
            }
        )
    return axes


def donut_segments(fractions: list[float]) -> list[dict]:
    """Segmen donut berbasis stroke-dasharray pada lingkaran r=15.9155 (keliling 100).

    fractions: bagian tiap segmen (jumlah <= 1). Mengembalikan offset/length
    dalam satuan persen keliling.
    """
    out = []
    offset = 25.0  # mulai dari atas
    for i, f in enumerate(fractions):
        length = max(f, 0) * 100
        out.append(
            {
                "class": SERIES_CLASSES[i % len(SERIES_CLASSES)],
                "dash": f"{length:.1f} {100 - length:.1f}",
                "offset": f"{offset:.1f}",
            }
        )
        offset -= length
    return out
