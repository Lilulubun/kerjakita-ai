"""Penjaga bahasa dan struktur antarmuka untuk HR: tanpa istilah internal, satu h1, landmark, kode periode ramah."""
from __future__ import annotations

import re
from html.parser import HTMLParser

from app import copy as ui


class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text: list[str] = []
        self.h1 = 0
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip += 1
        if tag == "h1":
            self.h1 += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip:
            self.text.append(data)


def _parse(html: str) -> _Text:
    p = _Text()
    p.feed(html)
    return p


def _pages(ids) -> list[str]:
    person = ids["person"]
    return [
        "/", "/employees", f"/employees/{person}", f"/employees/{person}/plan", f"/employees/{person}/history",
        "/review", "/plans", "/plans/team", "/reports", "/reports/patterns", "/reports/outputs", "/reports/basis",
        "/imports", "/setup", "/decisions", "/assistant", f"/themes/{ids['theme']}", "/evidence",
        f"/reports/print?kind=individual&person_id={person}", "/reports/print?kind=org",
    ]


def test_no_banned_words_in_rendered_pages(hr_client, ids):
    problems = []
    for path in _pages(ids):
        response = hr_client.get(path)
        assert response.status_code == 200, path
        text = " ".join(_parse(response.text).text)
        for word in ui.BANNED_WORDS:
            if re.search(rf"(?<![\w-]){re.escape(word)}(?![\w-])", text):
                problems.append((path, word))
    assert not problems, f"istilah internal/Inggris muncul di halaman HR: {problems}"


def test_no_raw_period_codes_or_internal_ids_in_pages(hr_client, ids):
    problems = []
    for path in _pages(ids):
        text = " ".join(_parse(hr_client.get(path).text).text)
        for pattern in (r"\b20\d\d-[HQ][1-4]\b", r"\bI[1-4]\b", r"\bP[12]\b"):
            if re.search(pattern, text):
                problems.append((path, pattern))
    assert not problems, f"kode periode/indikator mentah tampil: {problems}"


def test_every_page_has_one_h1_main_landmark_and_skip_link(hr_client, ids):
    for path in _pages(ids):
        if path.startswith("/reports/print"):
            continue
        html = hr_client.get(path).text
        assert _parse(html).h1 == 1, f"{path}: harus tepat satu h1"
        assert '<main class="page" id="isi"' in html and 'class="skip-link"' in html, path
        assert 'aria-current="page"' in html, f"{path}: menu aktif harus bertanda"


def test_theme_toggle_and_side_nav_present(hr_client):
    html = hr_client.get("/").text
    assert "data-theme-toggle" in html and 'class="sidebar"' in html and 'class="bottom-nav"' in html
    assert "Tanya Asisten" in html


def test_login_has_single_h1_and_no_nav(client):
    html = client.get("/login").text
    assert _parse(html).h1 == 1 and 'class="sidebar"' not in html


def test_period_label_and_number_formats():
    assert ui.period_label("2026-H1") == "Semester 1 2026"
    assert ui.period_label("2026-Q3") == "Kuartal 3 2026"
    assert ui.period_label("2026") == "Tahun 2026"
    assert ui.period_label("Musim panas") == "Musim panas"
    assert ui.period_text("naik pada 2026-H2 dan 2027-H1") == "naik pada Semester 2 2026 dan Semester 1 2027"
    assert ui.number(3.5) == "3,5" and ui.number(None) == "-"
    assert ui.signed(-1) == "−1,0" and ui.signed(0.4) == "+0,4"
    assert ui.plain(4.0) == "4" and ui.plain(3.5) == "3,5"
    assert ui.long_date("2027-01-28") == "28 Jan 2027"


def test_review_count_badge_in_nav(hr_client):
    from app import templating

    templating._REVIEW_COUNT["at"] = 0.0
    html = hr_client.get("/").text
    n = len(__import__("app.services.repository", fromlist=["x"]).review_people())
    assert n > 0 and f'aria-label="{n} orang"' in html


def test_flash_message_shown_once(hr_client):
    from conftest import form_post

    response = form_post(hr_client, "/decisions", page="/decisions", data={"title": "Keputusan toast uji"})
    assert response.status_code == 303
    first = hr_client.get("/decisions").text
    assert "Keputusan dicatat." in first
    assert "Keputusan dicatat." not in hr_client.get("/decisions").text


def test_chart_attributes_are_valid_json_specs(hr_client, ids):
    import html as htmllib
    import json

    for path in ("/reports/organization", "/reports/patterns", "/plans", "/plans/team", f"/employees/{ids['person']}", f"/employees/{ids['person']}/history"):
        page = hr_client.get(path).text
        specs = re.findall(r"data-chart='([^']*)'", page)
        assert specs, f"{path}: tidak ada grafik"
        for raw in specs:
            spec = json.loads(htmllib.unescape(raw))
            assert spec["$schema"].startswith("https://vega.github.io/schema/")
        assert "/static/vendor/vega/vega.min.js" in page and "/static/charts.js" in page
        assert "<details" in page and "Lihat data" in page or path.endswith("/history") or "/employees/" in path
