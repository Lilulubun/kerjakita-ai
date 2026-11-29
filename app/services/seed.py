"""Idempotent seed data for KerjaKitaAI: Business Development demo (PRD V4 §9).

1 role (Business Development), 8 people, 2 comparable cycles (2026-H1/H2)
plus an empty 2027-H1 cycle for the P3 demo import. 4 indicators, scale 1-5,
standard 4.0 for all (illustrative demo parameters, HR-configured, PIO-reviewed).

Raters per person per cycle: manager, peer, self. The spec says atasan (1),
sejawat (2), diri (1); schema 001 allows one row per assessor role, so the
two peers share the single 'peer' row.

Comments: 244 evidence rows (spec §4), generated from per-theme pools.
Each (person, cycle, theme) uses at most as many quotes as its pool holds,
so quotes stay unique per person-cycle and the seed stays idempotent.

No manager hierarchy: the spec defines no managers among the 8, so
manager_id stays NULL (repository person_detail and the tests handle it).

What the seed deliberately does NOT encode (schema 001 has no columns for
it; the demo narrator states it, the flag logic is future work per ticket 23):
- Hadi I4 scale change (1-5 -> 1-4 in P2): ratings stay 3/3; the change is
  carried by the 'Perubahan skala penilaian' theme + alert.
- Fajar I3 missing standard: indicators.target is per role, not per person,
  so it cannot be NULL for one person; carried by the 'Standar belum
  tersedia' theme + alert.
- IDP activity verification (§12: only verified-complete counts): plans
  status is closed/open/no_evidence in schema 001. The 4 Ana activities
  start 'open'; after the P3 demo import HR sets 2 of them to 'closed'
  (2/4 = 50%). The P3 file carries the activity statuses as extra columns;
  the import pipeline stores them as payload extras only.
"""
from __future__ import annotations

import psycopg
from psycopg.types.json import Jsonb

from ..db import connect

# (role name, [(indicator, target, unit, direction)])
ROLES = [
    ("Business Development", [
        ("Ketelitian dokumen", 4.0, "skor", "up"),
        ("Komunikasi klien", 4.0, "skor", "up"),
        ("Pengelolaan peluang", 4.0, "skor", "up"),
        ("Kolaborasi lintas tim", 4.0, "skor", "up"),
    ]),
]
INDICATORS = [ind[0] for ind in ROLES[0][1]]

# 2027-H1 is the empty P3 cycle: the demo imports Ana's P3 row into it.
CYCLES = [
    ("2026-H1", "2026-01-01", "2026-06-30"),
    ("2026-H2", "2026-07-01", "2026-12-31"),
    ("2027-H1", "2027-01-01", "2027-06-30"),
]

# Ana / Dina keep their V4 first names; the other five keep the old seed's
# full names (Budi Santoso is also the name the assistant tests use).
PEOPLE = [
    "Ana", "Budi Santoso", "Dina", "Eka Putra",
    "Fajar Nugroho", "Gita Maharani", "Hadi Prasetyo", "Citra Lestari",
]
ASSESSOR_ROLES = ("self", "peer", "manager")

# Average rating per indicator per period (spec §3). Budi I2 P2 is split
# per assessor (see BUDI_P2_SPLIT); every other cell is the same for all
# assessors. Rule for the other five: at most one below-standard cell per
# person-period, no persistent gap, no drop >= 1 point, no split >= 2.
_BASE_RATINGS: dict[str, dict[str, dict[str, int]]] = {
    "Ana": {
        "2026-H1": {"Ketelitian dokumen": 2, "Komunikasi klien": 3, "Pengelolaan peluang": 3, "Kolaborasi lintas tim": 3},
        "2026-H2": {"Ketelitian dokumen": 2, "Komunikasi klien": 3, "Pengelolaan peluang": 3, "Kolaborasi lintas tim": 4},
    },
    "Budi Santoso": {
        "2026-H1": {"Ketelitian dokumen": 3, "Komunikasi klien": 4, "Pengelolaan peluang": 3, "Kolaborasi lintas tim": 3},
        "2026-H2": {"Ketelitian dokumen": 3, "Komunikasi klien": 3, "Pengelolaan peluang": 3, "Kolaborasi lintas tim": 3},
    },
    "Dina": {
        "2026-H1": {"Ketelitian dokumen": 3, "Komunikasi klien": 3, "Pengelolaan peluang": 4, "Kolaborasi lintas tim": 3},
        "2026-H2": {"Ketelitian dokumen": 4, "Komunikasi klien": 4, "Pengelolaan peluang": 4, "Kolaborasi lintas tim": 4},
    },
    "Eka Putra": {
        "2026-H1": {"Ketelitian dokumen": 3, "Komunikasi klien": 4, "Pengelolaan peluang": 4, "Kolaborasi lintas tim": 4},
        "2026-H2": {"Ketelitian dokumen": 4, "Komunikasi klien": 4, "Pengelolaan peluang": 4, "Kolaborasi lintas tim": 4},
    },
    "Fajar Nugroho": {
        "2026-H1": {"Ketelitian dokumen": 4, "Komunikasi klien": 3, "Pengelolaan peluang": 3, "Kolaborasi lintas tim": 4},
        "2026-H2": {"Ketelitian dokumen": 4, "Komunikasi klien": 4, "Pengelolaan peluang": 3, "Kolaborasi lintas tim": 4},
    },
    "Gita Maharani": {
        "2026-H1": {"Ketelitian dokumen": 4, "Komunikasi klien": 3, "Pengelolaan peluang": 4, "Kolaborasi lintas tim": 4},
        "2026-H2": {"Ketelitian dokumen": 4, "Komunikasi klien": 4, "Pengelolaan peluang": 4, "Kolaborasi lintas tim": 4},
    },
    "Hadi Prasetyo": {
        # I4: 3 in both periods, but the scale changed in P2 (see module doc).
        "2026-H1": {"Ketelitian dokumen": 4, "Komunikasi klien": 4, "Pengelolaan peluang": 4, "Kolaborasi lintas tim": 3},
        "2026-H2": {"Ketelitian dokumen": 4, "Komunikasi klien": 4, "Pengelolaan peluang": 4, "Kolaborasi lintas tim": 3},
    },
    "Citra Lestari": {
        "2026-H1": {"Ketelitian dokumen": 4, "Komunikasi klien": 4, "Pengelolaan peluang": 3, "Kolaborasi lintas tim": 4},
        "2026-H2": {"Ketelitian dokumen": 4, "Komunikasi klien": 4, "Pengelolaan peluang": 4, "Kolaborasi lintas tim": 4},
    },
}

# Budi I2 P2 per assessor: manager 2, peer 4, self 3 (spec §3 case 2).
BUDI_P2_SPLIT = {"manager": 2, "peer": 4, "self": 3}

# Case-specific feedback; Ana P2 is empty on purpose (0 comments in P2).
FEEDBACK_OVERRIDE: dict[tuple[str, str, str], str] = {
    ("Ana", "2026-H1", "manager"): "Dokumentasi keputusan Ana belum konsisten — beberapa keputusan tidak tercatat dan pemeriksaan akhir sering terlewat.",
    ("Ana", "2026-H1", "peer"): "Ana cepat membantu saat insiden, tapi catatan keputusannya sulit diikuti tim.",
    ("Ana", "2026-H1", "self"): "Saya masih menunda menulis dokumentasi sampai mendekati tenggat.",
    ("Ana", "2026-H2", "manager"): "",
    ("Ana", "2026-H2", "peer"): "",
    ("Ana", "2026-H2", "self"): "",
    ("Budi Santoso", "2026-H2", "manager"): "Respons ke klien melambat, follow-up tidak tercatat.",
    ("Budi Santoso", "2026-H2", "peer"): "Komunikasi ke klien tetap cepat dan jelas.",
    ("Budi Santoso", "2026-H2", "self"): "Saya merasa komunikasi ke klien tetap terjaga, tapi pencatatan follow-up perlu diperbaiki.",
    ("Dina", "2026-H2", "manager"): "Ketelitian dokumen Dina mencapai standar; catatannya rapi dan mudah diikuti tim.",
    ("Dina", "2026-H2", "peer"): "Catatan keputusannya rapi dan mudah diikuti tim.",
    ("Dina", "2026-H2", "self"): "Saya mempertahankan kebiasaan mencatat keputusan setiap minggu.",
    ("Fajar Nugroho", "2026-H2", "manager"): "Standar pengelolaan peluang untuk Fajar belum ditetapkan, jadi penilaian I3 ditahan.",
    ("Hadi Prasetyo", "2026-H2", "manager"): "Skala penilaian kolaborasi berubah di P2, jadi angka Hadi tidak dibandingkan dengan P1.",
}

# Generic feedback pools (reused from the old seed; picked by person+cycle).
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
}

THEMES = [
    ("Konsistensi catatan keputusan", "risk", "Catatan keputusan belum konsisten antar periode, menyulitkan audit.", 0.6),
    ("Komunikasi klien", "pattern", "Komunikasi ke klien dinilai berbeda antar sumber — ada yang melihat melambat, ada yang melihat tetap cepat.", 0.7),
    ("Praktik baik yang dipertahankan", "strength", "Praktik kerja yang baik disebut sejawat dan layak didokumentasikan.", 0.75),
    ("Kolaborasi lintas tim", "pattern", "Kolaborasi lintas tim membaik; handover antar modul makin jelas.", 0.8),
    ("Pengelolaan peluang", "pattern", "Pengelolaan peluang berjalan stabil; follow-up dan pencatatan perlu dijaga.", 0.65),
    ("Perubahan skala penilaian", "pattern", "Skala penilaian kolaborasi lintas tim berubah di semester 2, sehingga kedua periode tidak dibandingkan.", 0.55),
    ("Standar belum tersedia", "risk", "Standar pengelolaan peluang untuk Fajar belum ditetapkan; penilaian ditahan sampai standar ada.", 0.6),
]

# Comment pools. Pool key -> (theme label, [quotes]). One theme can have
# several pools (Komunikasi klien: negative / positive / general).
COMMENT_POOLS: dict[str, tuple[str, list[str]]] = {
    "konsistensi": ("Konsistensi catatan keputusan", [
        "Dokumen keputusan tidak lengkap — langkah pemeriksaan terlewat.",
        "Beberapa keputusan tidak tercatat, tim harus bertanya ulang.",
        "Cek akhir dokumen sering terlewat sebelum dikirim ke klien.",
        "Notulen rapat tidak ditulis, keputusan minggu lalu hilang.",
        "Dokumen penawaran dikirim tanpa pemeriksaan akhir.",
        "Catatan keputusan ada, tapi tidak bisa diakses tim lain.",
        "Format pencatatan keputusan berbeda-beda tiap orang.",
        "Keputusan lisan tidak pernah ditulis, jadi sulit dilacak.",
        "Dokumen kontrak direvisi tanpa catatan perubahan.",
        "Pemeriksaan dokumen dilakukan terburu-buru sebelum tenggat.",
        "Beberapa dokumen penting tidak punya penanggung jawab pemeriksaan.",
        "Tim mengulang pekerjaan karena keputusan sebelumnya tidak tercatat.",
    ]),
    "kom_neg": ("Komunikasi klien", [
        "Respons ke klien melambat, follow-up tidak tercatat.",
        "Klien bertanya ulang karena jawaban pertama tidak jelas.",
        "Follow-up penawaran tidak tercatat, klien menunggu tanpa kabar.",
        "Email klien dibalas dua hari kemudian tanpa penjelasan.",
        "Janji check-in mingguan dengan klien terlewat dua kali.",
        "Klien komplain karena tidak ada yang mengabari progresnya.",
        "Informasi harga ke klien berbeda dengan yang disepakati internal.",
        "Panggilan klien tidak diangkat dan tidak ada panggilan balik.",
    ]),
    "kom_pos": ("Komunikasi klien", [
        "Komunikasi ke klien tetap cepat dan jelas.",
        "Klien memuji respons yang cepat dan solutif.",
        "Follow-up ke klien selalu tepat waktu.",
        "Penjelasan ke klien mudah dipahami, tidak bertele-tele.",
        "Check-in mingguan dengan klien berjalan konsisten.",
        "Klien merasa didengar; keluhannya ditindaklanjuti hari yang sama.",
        "Presentasi ke klien rapi dan meyakinkan.",
        "Koordinasi dengan klien lintas tim berjalan mulus.",
    ]),
    "kom_gen": ("Komunikasi klien", [
        "Komunikasi ke klien baik dan responsif.",
        "Klien mendapat kabar progres tanpa harus bertanya.",
        "Penawaran dijelaskan dengan sabar sampai klien paham.",
        "Ada satu-dua keterlambatan membalas, tapi segera diperbaiki.",
        "Nada komunikasi ke klien sopan dan profesional.",
        "Klien baru mendapat penjelasan onboarding yang jelas.",
    ]),
    "praktik": ("Praktik baik yang dipertahankan", [
        "Catatan keputusannya rapi dan mudah diikuti tim.",
        "Template pencatatan yang ia buat dipakai tim lain.",
        "Checklist sebelum kirim dokumen selalu dijalankan.",
        "Ia membagikan ringkasan keputusan setiap Jumat.",
        "Dokumentasi dirapikan tiap akhir minggu tanpa diminta.",
        "Cara ia mencatat risiko patut dicontoh tim.",
        "Ia meninjau ulang dokumen sebelum rapat, jadi diskusi efisien.",
        "Arsip keputusannya lengkap dan mudah dicari.",
    ]),
    "kolaborasi": ("Kolaborasi lintas tim", [
        "Handover antar modul jelas, insiden teratasi lebih cepat.",
        "Ia aktif membantu tim lain saat beban menumpuk.",
        "Rapat lintas tim berjalan efisien karena agendanya jelas.",
        "Ia berbagi konteks tanpa diminta, tim lain terbantu.",
        "Kolaborasi dengan tim produk membaik di periode ini.",
        "Ia menjadi penghubung yang baik antara tim dan klien.",
    ]),
    "peluang": ("Pengelolaan peluang", [
        "Pipeline tercatat rapi dan diperbarui tiap minggu.",
        "Peluang besar diprioritaskan dengan jelas.",
        "Follow-up prospek terjadwal dan tidak ada yang terlewat.",
        "Ia mencatat alasan peluang menang dan kalah.",
        "Perkiraan penutupan peluang realistis dan terukur.",
        "Ia mengusulkan strategi baru untuk peluang yang stagnan.",
    ]),
    "skala": ("Perubahan skala penilaian", [
        "Skala penilaian kolaborasi berubah di periode ini.",
        "Angka kolaborasi periode ini tidak bisa dibandingkan dengan periode lalu.",
        "Penilai memakai skala baru untuk kolaborasi lintas tim.",
        "Perubahan skala membuat tren kolaborasi tidak bisa dibaca.",
    ]),
    "standar": ("Standar belum tersedia", [
        "Standar pengelolaan peluang untuk orang ini belum ditetapkan.",
        "Tidak ada target tertulis untuk pengelolaan peluang.",
        "Penilaian peluang ditahan karena standarnya belum ada.",
        "Tim masih menunggu standar pengelolaan peluang dari HR.",
        "Tanpa standar, angka pengelolaan peluang hanya deskripsi.",
    ]),
}

# (person, cycle) -> [(pool key, assessor role, count)].
# Totals per spec §4: Ana 16/0, Budi 16/20, Dina 16/18, Eka 18/18,
# Fajar 8/6, Gita 18/18, Hadi 18/18, Citra 18/18 = 244 (P1 128, P2 116).
_MIX_18 = [
    ("kolaborasi", "manager", 2), ("kolaborasi", "peer", 2), ("kolaborasi", "self", 1),
    ("peluang", "manager", 2), ("peluang", "peer", 2), ("peluang", "self", 1),
    ("kom_gen", "manager", 2), ("kom_gen", "peer", 2),
    ("praktik", "peer", 2), ("praktik", "self", 2),
]
COMMENT_PLAN: dict[tuple[str, str], list[tuple[str, str, int]]] = {
    ("Ana", "2026-H1"): [
        ("konsistensi", "manager", 4), ("konsistensi", "peer", 5), ("konsistensi", "self", 3),
        ("kolaborasi", "peer", 2), ("kolaborasi", "manager", 2),
    ],
    ("Ana", "2026-H2"): [],
    ("Budi Santoso", "2026-H1"): [
        ("kom_gen", "manager", 2), ("kom_gen", "peer", 2), ("kom_gen", "self", 2),
        ("kolaborasi", "peer", 2), ("kolaborasi", "manager", 2),
        ("peluang", "manager", 2), ("peluang", "self", 2), ("praktik", "peer", 2),
    ],
    ("Budi Santoso", "2026-H2"): [
        ("kom_neg", "manager", 8), ("kom_pos", "peer", 8),
        ("peluang", "self", 2), ("kolaborasi", "self", 2),
    ],
    ("Dina", "2026-H1"): [
        ("praktik", "peer", 3), ("praktik", "manager", 3),
        ("kom_gen", "manager", 2), ("kom_gen", "peer", 2),
        ("kolaborasi", "peer", 2), ("kolaborasi", "self", 1),
        ("peluang", "manager", 2), ("peluang", "self", 1),
    ],
    ("Dina", "2026-H2"): [
        ("praktik", "peer", 4), ("praktik", "manager", 4),
        ("kom_gen", "manager", 2), ("kom_gen", "peer", 2),
        ("kolaborasi", "peer", 2), ("kolaborasi", "self", 1),
        ("peluang", "manager", 2), ("peluang", "self", 1),
    ],
    ("Eka Putra", "2026-H1"): list(_MIX_18),
    ("Eka Putra", "2026-H2"): list(_MIX_18),
    ("Fajar Nugroho", "2026-H1"): [
        ("standar", "manager", 2), ("standar", "peer", 2),
        ("peluang", "manager", 2), ("kolaborasi", "peer", 2),
    ],
    ("Fajar Nugroho", "2026-H2"): [
        ("standar", "manager", 2), ("standar", "self", 1),
        ("peluang", "peer", 2), ("kolaborasi", "self", 1),
    ],
    ("Gita Maharani", "2026-H1"): list(_MIX_18),
    ("Gita Maharani", "2026-H2"): list(_MIX_18),
    ("Hadi Prasetyo", "2026-H1"): list(_MIX_18),
    ("Hadi Prasetyo", "2026-H2"): [
        ("skala", "manager", 2), ("skala", "peer", 2),
        ("kolaborasi", "manager", 2), ("kolaborasi", "peer", 2),
        ("peluang", "manager", 2), ("peluang", "peer", 2),
        ("kom_gen", "manager", 2), ("kom_gen", "self", 1),
        ("praktik", "peer", 2), ("praktik", "self", 1),
    ],
    ("Citra Lestari", "2026-H1"): list(_MIX_18),
    ("Citra Lestari", "2026-H2"): list(_MIX_18),
}

# (theme label, cycle, kind, severity, action) — one alert per §7 queue item.
ALERTS = [
    ("Konsistensi catatan keputusan", "2026-H2", "new", "high",
     "Ketelitian dokumen Ana di bawah standar dua periode berturut-turut, dan umpan balik tertulis semester 2 kosong. Klarifikasi penyebabnya dulu sebelum menentukan tindakan."),
    ("Komunikasi klien", "2026-H2", "spike", "high",
     "Nilai komunikasi klien Budi turun dari 4 ke 2 menurut atasan, tetapi tetap 4 menurut rekan. Jangan dirata-rata; tanyakan contoh kejadian kepada keduanya."),
    ("Praktik baik yang dipertahankan", "2026-H2", "new", "low",
     "Ketelitian dokumen Dina mencapai standar di semester 2. Catat praktiknya agar bisa dibagikan ke tim."),
    ("Perubahan skala penilaian", "2026-H2", "new", "medium",
     "Skala penilaian kolaborasi lintas tim Hadi berubah di semester 2, jadi nilainya tidak dibandingkan dengan semester 1."),
    ("Standar belum tersedia", "2026-H2", "new", "medium",
     "Standar pengelolaan peluang untuk Fajar belum ditetapkan, jadi belum bisa dinilai di bawah atau di atas standar."),
]

# Ana IDP (spec §5): 4 activities, cycle 2026-H2, indicator I1, all 'open'
# (agreed, not yet executed). value_prev = Ana's I1 rating (2).
# Order matches the P3 file's idp_1..idp_4 status columns.
PLANS = [
    ("Tech Lead menyediakan template pencatatan keputusan (penanggung jawab: Tech Lead)", "Ketelitian dokumen", "open", 2, None, "2027-01-28"),
    ("Ana menerapkan template pada setiap keputusan (penanggung jawab: Ana)", "Ketelitian dokumen", "open", 2, None, "2027-01-28"),
    ("Manajer meninjau alokasi waktu inspeksi (penanggung jawab: Manajer)", "Ketelitian dokumen", "open", 2, None, "2027-01-28"),
    ("Ana + manajer meninjau bersama setiap minggu (penanggung jawab: keduanya)", "Ketelitian dokumen", "open", 2, None, "2027-01-28"),
]

DECISIONS = [
    ("Ana", "Konsistensi catatan keputusan",
     "Tinjau alokasi waktu inspeksi sebelum memutuskan pelatihan untuk Ana",
     "Penyebab nilai ketelitian Ana yang rendah belum diketahui dan umpan balik semester 2 kosong. Pelatihan bukan langkah pertama sebelum ada klarifikasi."),
    ("Budi Santoso", "Komunikasi klien",
     "Klarifikasi perbedaan perspektif komunikasi klien Budi dengan manajer dan sejawat",
     "Penilaian komunikasi klien Budi di semester 2 berbeda jauh antarpenilai (atasan 2, rekan 4), jadi tidak dirata-rata."),
]

RECIPES = [
    ("Ringkasan tema per periode", "Membaca semua umpan balik tertulis pada satu periode, mengelompokkannya per tema, lalu menulis ringkasan singkat dengan kutipan. Identitas penilai tidak pernah ditampilkan, hanya perannya.", 0),
    ("Daftar yang perlu ditinjau", "Menyusun maksimal enam hal yang perlu ditinjau HR, diurutkan dari yang paling mendesak, masing-masing dengan satu kalimat alasan dari bukti terbaru.", 1),
    ("Bahan diskusi per orang", "Untuk satu karyawan: menggabungkan nilai dari tiap peran penilai, kemajuan rencana, dan keputusan sebelumnya. Bagian yang belum ada buktinya ditulis 'belum ada bukti', bukan ditebak.", 2),
]


def ratings_for(person: str, cycle: str, assessor: str) -> dict[str, int]:
    """Ratings for one assessment row (spec §3)."""
    ratings = dict(_BASE_RATINGS[person][cycle])
    if person == "Budi Santoso" and cycle == "2026-H2" and assessor in BUDI_P2_SPLIT:
        ratings["Komunikasi klien"] = BUDI_P2_SPLIT[assessor]
    return ratings


def feedback_for(person: str, cycle: str, assessor: str) -> str:
    """Feedback text for one assessment row."""
    key = (person, cycle, assessor)
    if key in FEEDBACK_OVERRIDE:
        return FEEDBACK_OVERRIDE[key]
    pool = FEEDBACK[assessor]
    cycle_index = ["2026-H1", "2026-H2", "2027-H1"].index(cycle)
    return pool[(PEOPLE.index(person) + cycle_index) % len(pool)]


def planned_comments() -> list[tuple[str, str, str, str, str]]:
    """All 244 comments as (person, cycle, theme label, assessor, quote).

    Pure function (no DB) so the spec §4 counts can be verified offline.
    Pool offsets restart per (person, cycle); every (person, cycle, pool)
    uses at most as many quotes as the pool holds, so quotes are unique
    within a person-cycle.
    """
    rows: list[tuple[str, str, str, str, str]] = []
    for (person, cycle), plan in COMMENT_PLAN.items():
        offsets: dict[str, int] = {}
        for pool_key, assessor, count in plan:
            theme_label, pool = COMMENT_POOLS[pool_key]
            for _ in range(count):
                offset = offsets.get(pool_key, 0)
                rows.append((person, cycle, theme_label, assessor, pool[offset % len(pool)]))
                offsets[pool_key] = offset + 1
    return rows


def seed() -> None:
    with connect() as conn, conn.cursor() as cur:
        cur.executemany(
            "insert into cycles (label, starts_on, ends_on) values (%s, %s, %s) on conflict (label) do nothing",
            CYCLES,
        )
        cur.execute("select label, id from cycles")
        cycle_id = {row["label"]: row["id"] for row in cur.fetchall()}

        cur.execute("insert into roles (name) values (%s) on conflict (name) do nothing", (ROLES[0][0],))
        cur.execute("select id from roles where name = %s", (ROLES[0][0],))
        role_id = cur.fetchone()["id"]
        cur.executemany(
            "insert into indicators (role_id, name, target, unit, direction) values (%s, %s, %s, %s, %s) on conflict (role_id, name) do nothing",
            [(role_id, *ind) for ind in ROLES[0][1]],
        )

        # 8 people exactly. No manager hierarchy (see module doc).
        person_id: dict[str, int] = {}
        for name in PEOPLE:
            cur.execute("select id from people where name = %s order by id limit 1", (name,))
            row = cur.fetchone()
            if row is None:
                cur.execute(
                    "insert into people (name, role_id, team) values (%s, %s, %s) returning id",
                    (name, role_id, "Business Development"),
                )
                row = cur.fetchone()
            person_id[name] = row["id"]

        # assessments: 8 people x 2 cycles x 3 assessor roles = 48.
        # 2027-H1 stays empty (the P3 demo import fills Ana's row).
        for name in PEOPLE:
            for cycle_label in ("2026-H1", "2026-H2"):
                for assessor in ASSESSOR_ROLES:
                    cur.execute(
                        """
                        insert into assessments (person_id, cycle_id, assessor_role, ratings, feedback_text)
                        values (%s, %s, %s, %s, %s)
                        on conflict (person_id, cycle_id, assessor_role) do nothing
                        """,
                        (person_id[name], cycle_id[cycle_label], assessor,
                         Jsonb(ratings_for(name, cycle_label, assessor)),
                         feedback_for(name, cycle_label, assessor)),
                    )

        # themes: 7, unique on (label, first_cycle_id). source defaults to
        # 'manual' (migration 002), so analyze.py never deletes them.
        theme_id: dict[str, int] = {}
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
            theme_id[label] = new_id

        # evidence: 244 comments from the pools, each linked to its theme.
        for person, cycle_label, theme_label, assessor, quote in planned_comments():
            if _exists(
                cur,
                "select 1 from evidence where person_id = %s and cycle_id = %s and quote = %s",
                (person_id[person], cycle_id[cycle_label], quote),
            ):
                continue
            evidence_id = _insert(
                cur,
                """
                insert into evidence (person_id, cycle_id, theme_id, quote, assessor_role)
                values (%s, %s, %s, %s, %s) returning id
                """,
                (person_id[person], cycle_id[cycle_label], theme_id[theme_label], quote, assessor),
            )
            cur.execute(
                "insert into theme_evidence (theme_id, evidence_id) values (%s, %s) on conflict do nothing",
                (theme_id[theme_label], evidence_id),
            )

        for theme_label, cycle_label, kind, severity, action in ALERTS:
            cur.execute(
                """
                insert into alerts (theme_id, cycle_id, kind, severity, action)
                select %s, %s, %s, %s, %s
                where not exists (
                    select 1 from alerts where theme_id = %s and cycle_id = %s and kind = %s
                )
                """,
                (theme_id[theme_label], cycle_id[cycle_label], kind, severity, action,
                 theme_id[theme_label], cycle_id[cycle_label], kind),
            )

        for item, indicator_name, status, prev, now, due_on in PLANS:
            cur.execute(
                """
                insert into plans (person_id, cycle_id, item, indicator_id, status, value_prev, value_now, due_on)
                select %s, %s, %s, %s, %s, %s, %s, %s
                where not exists (
                    select 1 from plans where person_id = %s and cycle_id = %s and item = %s
                )
                """,
                (
                    person_id["Ana"], cycle_id["2026-H2"], item,
                    _indicator_id(cur, ROLES[0][0], indicator_name), status, prev, now, due_on,
                    person_id["Ana"], cycle_id["2026-H2"], item,
                ),
            )

        # Program IDP Ana (migrasi 004): 4 aktivitas plans di atas adalah
        # aktivitas program ini. Status 'disetujui' — rencana sudah disepakati.
        program_id = _insert(
            cur,
            """
            insert into programs (title, goal, method, starts_on, ends_on, status,
                                  success_indicator, cycle_id, created_by)
            select %s, %s, %s, %s, %s, 'disetujui', %s, %s, 'hr'
            where not exists (select 1 from programs where title = %s) returning id
            """,
            (
                "Dokumentasi keputusan yang konsisten",
                "Dokumen keputusan Ana lengkap dan mudah ditemukan tim.",
                "Coaching",
                "2026-12-01",
                "2027-01-28",
                ">= 8 dari 10 keputusan wajib terdokumentasi per checklist",
                cycle_id["2026-H2"],
                "Dokumentasi keputusan yang konsisten",
            ),
        )
        if program_id is None:
            cur.execute("select id from programs where title = %s", ("Dokumentasi keputusan yang konsisten",))
            program_id = cur.fetchone()["id"]
        cur.execute(
            "insert into program_participants (program_id, person_id) values (%s, %s) on conflict do nothing",
            (program_id, person_id["Ana"]),
        )
        cur.execute(
            "update plans set program_id = %s where person_id = %s and cycle_id = %s and program_id is null",
            (program_id, person_id["Ana"], cycle_id["2026-H2"]),
        )

        for person, theme_label, title, rationale in DECISIONS:
            cur.execute(
                """
                insert into decisions (person_id, theme_id, title, rationale)
                select %s, %s, %s, %s where not exists (select 1 from decisions where title = %s)
                """,
                (person_id[person], theme_id[theme_label], title, rationale, title),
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


def _indicator_id(cur: psycopg.Cursor, role_name: str, indicator_name: str) -> int:
    cur.execute(
        "select i.id from indicators i join roles r on r.id = i.role_id where r.name = %s and i.name = %s",
        (role_name, indicator_name),
    )
    return cur.fetchone()["id"]


if __name__ == "__main__":
    seed()
