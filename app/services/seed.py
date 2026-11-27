"""Idempotent seed data for KerjaKitaAI: 3 roles x 4 people, 2 cycles, 6 themes."""
from __future__ import annotations

import os

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

DB_URL = os.environ.get("DATABASE_URL", "postgresql://bubunnn@127.0.0.1:5433/kerjakita")

# (role name, [(indicator, target, unit, direction)])
ROLES = [
    ("Backend Engineer", [
        ("Kualitas kode", 4, "skor", "up"),
        ("Kecepatan rilis", 30, "hari", "down"),
        ("Dokumentasi API", 3, "dokumen", "up"),
        ("Kolaborasi tim", 4, "skor", "up"),
    ]),
    ("People Ops", [
        ("Ketepatan rekrutmen", 4, "skor", "up"),
        ("Kepuasan karyawan", 4, "skor", "up"),
        ("Waktu proses", 14, "hari", "down"),
        ("Dokumentasi kebijakan", 3, "dokumen", "up"),
    ]),
    ("Sales Lead", [
        ("Pipeline terkualifikasi", 20, "deal", "up"),
        ("Konversi penawaran", 30, "%", "up"),
        ("Retensi pelanggan", 90, "%", "up"),
        ("Cakupan wilayah", 5, "kota", "up"),
    ]),
]

CYCLES = [
    ("2026-H1", "2026-01-01", "2026-06-30"),
    ("2026-H2", "2026-07-01", "2026-12-31"),
]

# 12 people, 4 per role in order. Index 0 of each role manages the other three.
PEOPLE = [
    "Andi Pratama", "Budi Santoso", "Citra Lestari", "Dewi Anggraini",
    "Eka Putra", "Fajar Nugroho", "Gita Maharani", "Hadi Prasetyo",
    "Irwan Setiawan", "Joko Widodo", "Kiki Amelia", "Lukman Hakim",
]
PER_ROLE = 4
ASSESSOR_ROLES = ("self", "peer", "manager", "report")

FEEDBACK = {
    "self": [
        "Saya lebih percaya diri mengambil keputusan teknis, tapi masih menunda menulis dokumentasi sampai mendekati tenggat.",
        "Saya sudah lebih rutin mencatat keputusan penting, walaupun kadang lupa membagikannya ke tim.",
        "Target penjualan hampir tercapai, namun follow-up pelanggan masih kurang terjadwal.",
        "Saya belajar banyak dari review rekan; ke depan ingin lebih cepat meminta bantuan.",
    ],
    "peer": [
        "Komunikasinya saat insiden jauh lebih baik; dia paling cepat menjelaskan akar masalah ke tim lain.",
        "Sudah proaktif menawarkan bantuan, tapi kadang menumpuk pekerjaan sendiri karena sulit menolak.",
        "Presentasi hasilnya jelas dan terstruktur, cocok jadi contoh sesi berbagi ilmu internal.",
        "Komitmen deadline kuat; tinggal menjaga catatan serah terima supaya tidak perlu ditanya ulang.",
    ],
    "manager": [
        "Konsisten mengirim pekerjaan di atas target; siap diberi tanggung jawab lintas modul periode berikutnya.",
        "Perlu memperbaiki dokumentasi keputusan agar tim tidak bergantung padanya untuk konteks harian.",
        "Kemampuan negosiasi dengan klien meningkat tajam; pertahankan ritme check-in mingguan.",
        "Inisiatif tinggi dan jeli melihat risiko; latih delegasi agar beban kerjanya lebih sehat.",
    ],
    "report": [
        "Arah yang diberikan jelas dan suka mendengarkan masukan tim sebelum memutuskan.",
        "Kadang terlalu detail memeriksa pekerjaan kami, tapi sekarang mulai lebih percaya.",
        "Memberi ruang tumbuh bagi bawahan dan tidak ragu memberi apresiasi di forum.",
        "Feedback-nya spesifik dan bisa ditindaklanjuti; jadwal one-on-one perlu lebih konsisten.",
    ],
}

THEMES = [
    ("Kolaborasi lintas tim", "pattern", "Komunikasi lintas modul membaik; insiden teratasi lebih cepat karena handover jelas.", 0.8),
    ("Dokumentasi menumpuk", "risk", "Dokumentasi API dan keputusan masih dikerjakan mendekati tenggat.", 0.7),
    ("Konsistensi catatan keputusan", "risk", "Catatan keputusan belum konsisten antar periode, menyulitkan audit.", 0.6),
    ("Keberanian menyampaikan masukan", "strength", "Umpan balik mulai langsung, spesifik, dan berbasis data.", 0.75),
    ("Pemilik scope jelas", "strength", "Penolakan scope kini disertai alternatif dan justifikasi.", 0.65),
    ("Kecepatan rilis", "pattern", "Rilis lebih sering setelah modul dipecah menjadi unit kecil.", 0.55),
]

ALERTS = [
    (0, "2026-H2", "new", "high", "Tindak lanjuti dokumentasi API pembayaran sebelum rilis H2."),
    (1, "2026-H2", "spike", "medium", "Spike keluhan dokumentasi: adakan klinik dokumentasi lintas tim."),
    (2, "2026-H1", "new", "medium", "Catatan keputusan belum konsisten; terapkan template mingguan."),
    (3, "2026-H2", "spike", "low", "Umpan balik positif meningkat; dokumentasikan praktik terbaiknya."),
    (4, "2026-H2", "new", "high", "Scope tanpa acceptance criteria masih muncul; wajibkan sebelum estimasi."),
    (5, "2026-H1", "spike", "medium", "Kecepatan rilis turun di awal H1; pantau ukuran modul."),
]

# (person index, cycle index, item, indicator name, status, value_prev, value_now)
PLANS = [
    (0, 0, "Tulis RFC satu halaman sebelum membangun fitur baru", "Kualitas kode", "closed", 2, 4),
    (0, 1, "Pertahankan median review PR di bawah satu hari", "Kualitas kode", "open", 3, 4),
    (1, 0, "Lengkapi dokumentasi API pembayaran", "Dokumentasi API", "open", 1, 3),
    (2, 1, "Rutin menulis catatan keputusan mingguan", "Dokumentasi API", "no_evidence", None, None),
    (4, 0, "Latihan menulis laporan insiden terstruktur", "Dokumentasi kebijakan", "no_evidence", None, None),
    (5, 1, "Percepat onboarding dari 14 menjadi 10 hari", "Waktu proses", "open", 14, 10),
    (6, 0, "Survey kepuasan karyawan bulanan", "Kepuasan karyawan", "closed", 3, 4),
    (8, 1, "Naikkan konversi penawaran menjadi 35%", "Konversi penawaran", "open", 28, 33),
    (9, 0, "Tambah dua kota baru di cakupan wilayah", "Cakupan wilayah", "closed", 3, 5),
    (10, 1, "Retensi pelanggan enterprise di atas 92%", "Retensi pelanggan", "no_evidence", 90, None),
]

DECISIONS = [
    ("Promosikan Andi Pratama menjadi Senior Backend Engineer", "Rating agregat tertinggi dua periode berturut-turut; pemilik scope dan dokumentasi membaik konsisten."),
    ("Perpanjang kontrak Fajar Nugroho di People Ops", "Performa stabil dengan target dokumentasi yang terukur untuk periode berikutnya."),
    ("Rotasi Kiki Amelia sebagai Sales Lead wilayah timur", "Konversi kuat di H1, bukti H2 belum cukup untuk wilayah baru."),
]

RECIPES = [
    ("Ringkasan tema per periode", "Baca assessments dan evidence satu periode, kelompokkan kutipan per tema, tulis ringkasan maksimal lima kalimat dengan kutipan peran tanpa identitas penilai.", 0),
    ("Alert digest", "Susun maksimal enam aksi dashboard dari alerts berstatus open, urutkan berdasarkan severity, tambahkan satu kalimat konteks evidence terbaru per alert.", 1),
    ("Brief review per orang", "Untuk satu orang: gabungkan rating empat peran, progres plan, dan keputusan; tandai celah bukti sebagai belum ada bukti, bukan asumsi.", 2),
]


def role_of(index: int) -> str:
    return ROLES[index // PER_ROLE][0]


def seed() -> None:
    with psycopg.connect(DB_URL, row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.executemany(
            "insert into cycles (label, starts_on, ends_on) values (%s, %s, %s) on conflict (label) do nothing",
            CYCLES,
        )
        cur.execute("select label, id from cycles")
        cycle_id = {row["label"]: row["id"] for row in cur.fetchall()}

        role_id: dict[str, int] = {}
        role_indicators: dict[str, list[str]] = {}
        for role_name, indicators in ROLES:
            cur.execute("insert into roles (name) values (%s) on conflict (name) do nothing", (role_name,))
            cur.execute("select id from roles where name = %s", (role_name,))
            role_id[role_name] = cur.fetchone()["id"]
            cur.executemany(
                "insert into indicators (role_id, name, target, unit, direction) values (%s, %s, %s, %s, %s) on conflict (role_id, name) do nothing",
                [(role_id[role_name], *ind) for ind in indicators],
            )
            role_indicators[role_name] = [ind[0] for ind in indicators]

        # 12 people exactly. The first of each role is the manager for the other three.
        person_id: dict[str, int] = {}
        for index, name in enumerate(PEOPLE):
            cur.execute("select id from people where name = %s order by id limit 1", (name,))
            row = cur.fetchone()
            if row is None:
                cur.execute(
                    "insert into people (name, role_id) values (%s, %s) returning id",
                    (name, role_id[role_of(index)]),
                )
                row = cur.fetchone()
            person_id[name] = row["id"]

        for index, name in enumerate(PEOPLE):
            manager = PEOPLE[(index // PER_ROLE) * PER_ROLE]
            if manager == name:
                continue
            cur.execute(
                "update people set manager_id = %s where id = %s and manager_id is distinct from %s",
                (person_id[manager], person_id[name], person_id[manager]),
            )

        # assessments: 12 people x 2 cycles x 4 assessor roles = 96
        for index, name in enumerate(PEOPLE):
            indicators = role_indicators[role_of(index)]
            for cycle_index, (cycle_label, _, _) in enumerate(CYCLES):
                for assessor in ASSESSOR_ROLES:
                    feedback = FEEDBACK[assessor][(index + cycle_index) % len(FEEDBACK[assessor])]
                    ratings = {
                        indicator: min(5, 3 + ((index + cycle_index + offset) % 3))
                        for offset, indicator in enumerate(indicators)
                    }
                    cur.execute(
                        """
                        insert into assessments (person_id, cycle_id, assessor_role, ratings, feedback_text)
                        values (%s, %s, %s, %s, %s)
                        on conflict (person_id, cycle_id, assessor_role) do nothing
                        """,
                        (person_id[name], cycle_id[cycle_label], assessor, Jsonb(ratings), feedback),
                    )

        # themes: 6, unique on (label, first_cycle_id)
        theme_id: list[int] = []
        for label, kind, summary, confidence in THEMES:
            new_id = _insert(
                cur,
                """
                insert into themes (label, kind, summary, confidence, first_cycle_id)
                values (%s, %s, %s, %s, %s)
                on conflict (label, first_cycle_id) do nothing returning id
                """,
                (label, kind, summary, confidence, cycle_id["2026-H1"]),
            )
            if new_id is None:
                cur.execute("select id from themes where label = %s order by id limit 1", (label,))
                new_id = cur.fetchone()["id"]
            theme_id.append(new_id)

        # evidence: 2 per person per cycle = 48, each linked to a theme
        for index, name in enumerate(PEOPLE):
            for cycle_index, (cycle_label, _, _) in enumerate(CYCLES):
                for assessor, theme_index in (("manager", index % len(THEMES)), ("peer", (index + 1) % len(THEMES))):
                    quote = FEEDBACK[assessor][(index + cycle_index) % len(FEEDBACK[assessor])]
                    if _exists(
                        cur,
                        "select 1 from evidence where person_id = %s and cycle_id = %s and quote = %s",
                        (person_id[name], cycle_id[cycle_label], quote),
                    ):
                        continue
                    evidence_id = _insert(
                        cur,
                        """
                        insert into evidence (person_id, cycle_id, theme_id, quote, assessor_role)
                        values (%s, %s, %s, %s, %s) returning id
                        """,
                        (person_id[name], cycle_id[cycle_label], theme_id[theme_index], quote, assessor),
                    )
                    cur.execute(
                        "insert into theme_evidence (theme_id, evidence_id) values (%s, %s) on conflict do nothing",
                        (theme_id[theme_index], evidence_id),
                    )

        for theme_index, cycle_label, kind, severity, action in ALERTS:
            cur.execute(
                """
                insert into alerts (theme_id, cycle_id, kind, severity, action)
                select %s, %s, %s, %s, %s
                where not exists (
                    select 1 from alerts where theme_id = %s and cycle_id = %s and kind = %s
                )
                """,
                (theme_id[theme_index], cycle_id[cycle_label], kind, severity, action,
                 theme_id[theme_index], cycle_id[cycle_label], kind),
            )

        for person_index, cycle_index, item, indicator_name, status, prev, now in PLANS:
            name = PEOPLE[person_index]
            role_name = role_of(person_index)
            cur.execute(
                """
                insert into plans (person_id, cycle_id, item, indicator_id, status, value_prev, value_now)
                select %s, %s, %s, %s, %s, %s, %s
                where not exists (
                    select 1 from plans where person_id = %s and cycle_id = %s and item = %s
                )
                """,
                (
                    person_id[name], cycle_id[CYCLES[cycle_index][0]], item,
                    _indicator_id(cur, role_name, indicator_name), status, prev, now,
                    person_id[name], cycle_id[CYCLES[cycle_index][0]], item,
                ),
            )

        for title, rationale in DECISIONS:
            cur.execute(
                "insert into decisions (title, rationale) select %s, %s where not exists (select 1 from decisions where title = %s)",
                (title, rationale, title),
            )

        for title, body, sort in RECIPES:
            cur.execute(
                "insert into agent_recipes (title, body, sort) select %s, %s, %s where not exists (select 1 from agent_recipes where title = %s)",
                (title, body, sort, title),
            )
        conn.commit()

    print("seed ok")


def _insert(cur: psycopg.Cursor, sql: str, params: tuple) -> int | None:
    cur.execute(sql, params)
    row = cur.fetchone()
    return row["id"] if row else None


def _exists(cur: psycopg.Cursor, sql: str, params: tuple) -> bool:
    cur.execute(sql, params)
    return cur.fetchone() is not None


def _person_id(cur: psycopg.Cursor, name: str) -> int:
    cur.execute("select id from people where name = %s order by id limit 1", (name,))
    return cur.fetchone()["id"]


def _indicator_id(cur: psycopg.Cursor, role_name: str, indicator_name: str) -> int:
    cur.execute(
        "select i.id from indicators i join roles r on r.id = i.role_id where r.name = %s and i.name = %s",
        (role_name, indicator_name),
    )
    return cur.fetchone()["id"]


if __name__ == "__main__":
    seed()

