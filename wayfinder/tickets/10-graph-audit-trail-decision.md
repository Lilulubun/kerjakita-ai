# Keputusan jejak audit / graph (output 5)

- Type: wayfinder:grilling (HITL)
- Status: **closed (resolved 2026-11-27)**
- Blocked by: none

## Resolution

Jejak audit (output 5) defaultnya daftar "jejak bukti" berbahasa sehari-hari (klaim → kutipan verbatim → penilai → sumber → keputusan, progressive disclosure); graph menjadi toggle sekunder "Lihat sebagai graf" di dalam tampilan jejak bukti. Graph tidak masuk dashboard dan bukan layar sendiri. Dijangkau kontekstual dari tiap klaim (tautan "Lihat bukti") dan dari seksi "Jejak bukti" di tampilan per orang. Fungsi output 5 tetap; yang berubah bentuk penyajiannya; model graf tetap di belakang.

## Question

Terima, ubah, atau tolak usulan riset tiket 09 tentang bentuk jejak audit (output 5) untuk pengguna HR non-IT?

## Context

Riset: [temuan riset UI/UX](./09-ux-dashboard-graph-non-it-findings.md).

Usulan riset (bukan keputusan):

- **Fungsi output 5 tetap** (jejak audit: orang → target → indikator → bukti → penilai → keputusan). Yang berubah hanya **bentuk penyajian** untuk pengguna non-IT — model datanya (graf) tetap di belakang.
- **Bentuk default: daftar "jejak bukti" berbahasa sehari-hari**, per klaim, dengan progressive disclosure: klaim → kutipan verbatim → penilai (peran, anonim) → sumber/impor → keputusan.
- **Graf menjadi tombol sekunder** "Lihat sebagai graf" di dalam tampilan jejak bukti — tidak pernah default, tidak pernah di dashboard, tidak pernah satu-satunya jalan masuk.
- **Titik masuk kontekstual**, bukan layar sendiri: dari setiap klaim/rekomendasi (output 1–4) lewat "Lihat bukti"; dari detail tema (output 6) lewat kutipan; dari tampilan per orang lewat seksi "Jejak bukti".
- Alasan: graph sebagai layar sendiri / default dinilai severity 3 (H2: node/edge bukan konsep HR; H6: beban hafalan; beban kognitif: semua tampil sekaligus) dan severity 4 sebagai satu-satunya jalan audit. Daftar kronologis juga menjawab pertanyaan temporal output 7 (graf tidak menunjukkan waktu).

Yang dipertaruhkan: kesan pertama pengguna non-IT ("alat untuk orang IT" vs "alat HR"), kemudahan menjawab gugatan atas klaim, dan Demo Day (graph sebagai gambaran umum masih bisa ditunjukkan lewat toggle sekunder).

## Decisions this ticket must NOT make

- Isi dashboard selain yang terkait jejak bukti (sudah diputuskan di tiket 01).
- Nasib layar "Analisis AI" (usulan pensiun dari riset — tiket terpisah bila Nawal mau membahasnya).
