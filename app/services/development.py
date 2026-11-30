
"""Draf rekomendasi kontekstual untuk diskusi pengembangan."""

GUIDANCE = {
    "ketelitian dokumen": {
        "questions": [
            "Apakah standar dan format dokumen sudah dipahami?",
            "Apakah prosedur pemeriksaan akhir sudah tersedia dan dijalankan?",
            "Apakah waktu dan beban kerja memungkinkan pemeriksaan menyeluruh?",
        ],
        "actions": [
            (
                "Keterampilan pemeriksaan belum memadai",
                "Coaching dan latihan pemeriksaan dokumen."
            ),
            (
                "Prosedur pemeriksaan belum jelas",
                "Susun checklist dan standar pemeriksaan."
            ),
            (
                "Waktu pengerjaan tidak memadai",
                "Evaluasi beban kerja dan alokasi waktu."
            ),
        ],
        "measure": (
            "Persentase dokumen yang memenuhi "
            "checklist pemeriksaan."
        ),
        "themes": [
            "konsistensi catatan keputusan"
        ],
    },

    "pengelolaan peluang": {
        "questions": [
            "Apakah tahapan dan kriteria pipeline sudah jelas?",
            "Apakah tindak lanjut peluang dilakukan dan dicatat secara konsisten?",
            "Apakah informasi dan dukungan kerja sudah memadai?",
        ],
        "actions": [
            (
                "Keterampilan pengelolaan pipeline belum memadai",
                "Coaching pengelolaan pipeline menggunakan kasus aktual."
            ),
            (
                "Proses tindak lanjut belum terstruktur",
                "Susun jadwal dan prosedur tindak lanjut peluang."
            ),
            (
                "Informasi peluang tidak lengkap",
                "Perbaiki mekanisme pencatatan dan akses informasi."
            ),
        ],
        "measure": (
            "Persentase peluang aktif yang memiliki "
            "status dan rencana tindak lanjut terdokumentasi."
        ),
        "themes": [
            "pengelolaan peluang"
        ],
    },

    "kolaborasi lintas tim": {
        "questions": [
            "Apakah pembagian tanggung jawab sudah jelas?",
            "Apakah informasi serah terima pekerjaan disampaikan secara lengkap?",
            "Apakah ada hambatan koordinasi atau ketergantungan antarunit?",
        ],
        "actions": [
            (
                "Keterampilan koordinasi belum memadai",
                "Coaching koordinasi dan komunikasi lintas fungsi."
            ),
            (
                "Pembagian peran belum jelas",
                "Perjelas tanggung jawab dan alur serah terima."
            ),
            (
                "Hambatan komunikasi antarunit",
                "Perbaiki mekanisme koordinasi dan eskalasi masalah."
            ),
        ],
        "measure": (
            "Persentase serah terima pekerjaan "
            "yang memenuhi standar kelengkapan informasi."
        ),
        "themes": [
            "kolaborasi lintas tim"
        ],
    },

    "komunikasi klien": {
        "questions": [
            "Apakah standar komunikasi dan waktu respons sudah jelas?",
            "Apakah informasi kebutuhan klien tersedia secara lengkap?",
            "Apakah ada hambatan keterampilan, koordinasi, atau beban kerja?",
        ],
        "actions": [
            (
                "Keterampilan komunikasi belum memadai",
                "Coaching komunikasi menggunakan contoh pekerjaan."
            ),
            (
                "Standar respons belum jelas",
                "Perjelas standar layanan dan tindak lanjut klien."
            ),
            (
                "Informasi internal tidak lengkap",
                "Perbaiki proses pertukaran informasi antartim."
            ),
        ],
        "measure": (
            "Persentase komunikasi dan tindak lanjut "
            "yang memenuhi standar layanan organisasi."
        ),
        "themes": [
            "komunikasi klien"
        ],
    },
}


def build_recommendations(profile, evidence):

    if not profile:
        return {}

    result = {}

    for row in profile.get("rows", []):

        name = row["indicator"]
        key = name.strip().casefold()
        config = GUIDANCE.get(key)

        if row.get("split"):

            result[name] = {
                "status": "klarifikasi",
                "questions": [
                    "Dalam situasi apa setiap penilai mengamati indikator ini?",
                    "Apa contoh perilaku yang mendasari masing-masing nilai?",
                    "Apakah standar dan kesempatan observasi penilai sebanding?",
                ],
                "actions": [
                    (
                        "Perbedaan konteks pengamatan",
                        "Kumpulkan bukti dari situasi yang sebanding."
                    ),
                    (
                        "Perbedaan pemahaman standar",
                        "Lakukan kalibrasi penilaian."
                    ),
                ],
                "measure": (
                    "Kelengkapan bukti dan hasil "
                    "klarifikasi antarpenilai."
                ),
                "evidence": [],
            }
            continue

        if row.get("target") is None:
            continue

        gap = row.get("gap")

        if gap is None or gap >= 0:
            continue

        if config is None:

            result[name] = {
                "status": "pengembangan",
                "questions": [
                    f"Apa standar perilaku atau hasil kerja untuk {name}?",
                    "Hambatan apa yang dialami dalam mencapai standar?",
                    "Apakah tersedia contoh pekerjaan dan bukti penilaian?",
                ],
                "actions": [],
                "measure": (
                    "Tentukan ukuran keberhasilan "
                    "setelah kebutuhan diklarifikasi."
                ),
                "evidence": [],
            }
            continue

        relevant = []

        for item in evidence or []:

            theme = str(
                item.get("theme_label") or ""
            ).strip().casefold()

            if (
                theme in config["themes"]
                and item.get("cycle_label") == profile.get("cycle")
                and item.get("quote")
            ):
                relevant.append(item)

        result[name] = {
            "status": "pengembangan",
            "questions": config["questions"],
            "actions": config["actions"],
            "measure": config["measure"],
            "evidence": relevant[:3],
        }

    return result


# Rekomendasi utama berdasarkan kecukupan data.
# Tidak menyimpulkan penyebab atau sentimen secara otomatis.

REVIEW_CONTEXT = {
    "ketelitian dokumen": (
        "Tinjau contoh dokumen, standar pemeriksaan, "
        "catatan revisi dan prosedur pemeriksaan akhir."
    ),
    "pengelolaan peluang": (
        "Tinjau catatan pipeline, riwayat tindak lanjut "
        "peluang dan standar pengelolaan peluang."
    ),
    "kolaborasi lintas tim": (
        "Tinjau pembagian tanggung jawab, catatan "
        "koordinasi dan contoh serah terima pekerjaan."
    ),
    "komunikasi klien": (
        "Tinjau contoh komunikasi klien, standar "
        "layanan dan catatan tindak lanjut."
    ),
}


def enrich_recommendations(profile, recommendations):

    rows = (profile or {}).get("rows", [])

    for row in rows:

        name = row["indicator"]
        key = name.strip().casefold()

        context = REVIEW_CONTEXT.get(
            key,
            "Tinjau contoh pekerjaan dan standar indikator terkait."
        )

        if row.get("split"):

            rec = recommendations.setdefault(name, {})

            rec.update({
                "primary": "Klarifikasi perspektif antarpenilai",
                "basis": (
                    "Terdapat perbedaan nilai yang memenuhi "
                    "aturan ketidaksepakatan sistem."
                ),
                "next_action": (
                    "Kumpulkan contoh perilaku dari setiap "
                    "peran penilai dan diskusikan perbedaan "
                    "konteks pengamatan. " + context
                ),
                "objective": (
                    "Memperoleh dasar penilaian yang "
                    "dapat dibandingkan."
                ),
                "evidence_status": "Memerlukan klarifikasi",
                "validation_required": True,
            })

            continue

        if row.get("target") is None:

            recommendations[name] = {
                "status": "klarifikasi_standar",
                "primary": "Tetapkan standar kinerja",
                "basis": (
                    "Standar organisasi belum tersedia."
                ),
                "next_action": (
                    "Diskusikan dan tetapkan standar "
                    "indikator bersama pihak berwenang."
                ),
                "objective": (
                    "Memiliki dasar pembanding yang jelas."
                ),
                "evidence_status": "Standar belum tersedia",
                "questions": [],
                "actions": [],
                "evidence": [],
                "validation_required": True,
            }

            continue

        gap = row.get("gap")

        if gap is None or gap >= 0:
            continue

        rec = recommendations.get(name)

        if not rec:
            continue

        evidence = rec.get("evidence", [])

        if not evidence:

            rec.update({
                "primary": "Kumpulkan bukti pekerjaan",
                "basis": (
                    "Nilai aktual berada di bawah standar, "
                    "tetapi belum ditemukan kandidat kutipan "
                    "dari tema terkait pada periode ini."
                ),
                "next_action": (
                    context + " Kumpulkan contoh pekerjaan "
                    "bersama karyawan dan atasan."
                ),
                "objective": (
                    "Memperoleh informasi untuk "
                    "mengklarifikasi penyebab kesenjangan."
                ),
                "evidence_status": (
                    "Kandidat bukti terkait belum ditemukan"
                ),
            })

        else:

            roles = {
                e.get("assessor_role")
                for e in evidence
                if e.get("assessor_role")
            }

            if roles == {"self"}:
                source_note = (
                    "Kandidat kutipan yang ditampilkan "
                    "berasal dari penilaian diri sendiri. "
                    "Perlu dibandingkan dengan sumber lain."
                )
            else:
                source_note = (
                    "Relevansi isi kutipan terhadap "
                    "indikator perlu diverifikasi."
                )

            rec.update({
                "primary": (
                    "Verifikasi kesenjangan melalui "
                    "review pekerjaan aktual"
                ),
                "basis": (
                    "Nilai aktual berada di bawah standar "
                    "dan terdapat kandidat kutipan dari "
                    "tema terkait. " + source_note
                ),
                "next_action": (
                    context + " Bandingkan dengan "
                    "umpan balik yang tersedia."
                ),
                "objective": (
                    "Mengklarifikasi hubungan antara "
                    "hasil penilaian dan perilaku kerja."
                ),
                "evidence_status": (
                    "Kandidat bukti perlu diverifikasi"
                ),
            })

        rec["validation_required"] = True

    return recommendations
