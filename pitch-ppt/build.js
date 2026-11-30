/* Deck pitch KerjaKitaAI — ANGEL Innovation Hackathon 2026 (1 Desember 2026).
   Cerita satu karyawan demo (Budi) dari masalah sampai solusi. Semua angka dan
   kutipan berasal dari data demo aplikasi; gambar layar adalah tangkapan asli.
   Gaya: headline grotesk ringan, kata kunci berwarna, motif kotak piksel, warna aplikasi.
   Jalankan: npm install && npm run build  →  KerjaKitaAI-Pitch-ANGEL-2026.pptx */
const fs = require('fs');
const path = require('path');
const pptxgen = require('pptxgenjs');

const APPLY_THEME =
  process.env.APPLY_THEME ||
  '/root/.claude/skills/synced/2a6e5433-8924-46a1-8e75-81311b081d16_8cdcc2b0-e791-4f1e-b8b8-10c40474ce6d/pptx/scripts/apply_theme.js';
const OUT = path.join(__dirname, 'KerjaKitaAI-Pitch-ANGEL-2026.pptx');
const IMG = (f) => path.join(__dirname, 'images', f);

/* Warna aplikasi (static/app.css, Emerald Theme + tint mint di UI). */
const THEME = {
  name: 'KerjaKitaAI',
  headFontFace: 'Arial',
  bodyFontFace: 'Arial',
  colors: {
    dk1: '172B25', // teks aplikasi
    lt1: 'FFFFFF',
    dk2: '065C48', // emerald gelap (hover/hero)
    lt2: 'F4F7F5', // latar halaman aplikasi
    accent1: '08785E', // emerald brand
    accent2: 'DFF2EA', // mint pucat (item aktif di sidebar)
    accent3: 'A8DCC6', // mint sedang
    accent4: '5B6F68', // teks redup
    accent5: 'B7E6D3', // mint terang untuk teks di latar gelap
    accent6: 'D9902B', // amber (badge "perlu perhatian")
    hlink: '08785E',
    folHlink: '065C48',
  },
};

async function main() {
  if (!fs.existsSync(APPLY_THEME)) {
    throw new Error('apply_theme.js tidak ditemukan. Set APPLY_THEME ke path skrip itu; tanpa langkah tema, warna deck jatuh ke palet bawaan Office. File .pptx yang sudah ada di repo tetap bisa dipakai.');
  }
  const pres = new pptxgen();
  pres.layout = 'LAYOUT_WIDE'; // 13.333 x 7.5 in
  pres.title = 'KerjaKitaAI — Pitch ANGEL Innovation Hackathon 2026';
  pres.author = 'Tim KerjaKitaAI';
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  const C = pres.SchemeColor;
  const W = 13.333;
  const M = 0.6;

  /* ── Chrome per layout: logo kiri atas, pil nomor kanan atas ── */
  const chrome = (dark) => [
    { rect: { x: M, y: 0.42, w: 0.24, h: 0.24, fill: { color: dark ? C.accent2 : C.accent1 } } },
    { text: { text: 'K', options: { x: M, y: 0.42, w: 0.24, h: 0.24, align: 'center', valign: 'middle', fontSize: 10, bold: true, color: dark ? C.accent1 : C.background1, margin: 0 } } },
    { text: { text: 'KerjaKitaAI', options: { x: M + 0.32, y: 0.39, w: 2.5, h: 0.3, fontSize: 12, color: dark ? C.background1 : C.text1, margin: 0, valign: 'middle' } } },
    { rect: { x: W - M - 0.5, y: 0.4, w: 0.5, h: 0.28, fill: { color: dark ? C.text2 : C.accent2 } } },
  ];
  const num = (dark) => ({ x: W - M - 0.5, y: 0.4, w: 0.5, h: 0.28, fontSize: 9, color: dark ? C.accent5 : C.accent1, align: 'center', valign: 'middle', margin: 0 });
  const titlePh = (dark, w = 8.2) => ({
    placeholder: { options: { name: 'title', type: 'title', x: M, y: 1.0, w, h: 1.75, fontFace: 'Arial', fontSize: 40, color: dark ? C.background1 : C.text1, margin: 0, valign: 'top', align: 'left', lineSpacingMultiple: 0.9, charSpacing: -1 }, text: '' },
  });

  pres.defineSlideMaster({ title: 'Sampul', background: { color: C.accent2 }, objects: chrome(false) });
  pres.defineSlideMaster({ title: 'Terang', background: { color: C.background2 }, objects: [...chrome(false), titlePh(false)], slideNumber: num(false) });
  pres.defineSlideMaster({ title: 'Gelap', background: { color: C.text2 }, objects: [...chrome(true), titlePh(true, 9.6)], slideNumber: num(true) });

  /* ── Helpers ─────────────────────────────────────────────── */
  const ink = (dark) => (dark ? C.background1 : C.text1);
  const hi = (dark) => (dark ? C.accent5 : C.accent1);
  /* Judul dua warna: [teks biasa, kata kunci] per baris. */
  const title = (s, lines, dark = false) =>
    s.addText(
      lines.flatMap(([plain, key], i) => {
        const last = i === lines.length - 1;
        const runs = [];
        if (plain) runs.push({ text: plain, options: { color: ink(dark), breakLine: !key && !last } });
        if (key) runs.push({ text: key, options: { color: hi(dark), breakLine: !last } });
        return runs;
      }),
      { placeholder: 'title' }
    );
  const text = (s, t, o) => s.addText(t, { margin: 0, isTextBox: true, fontFace: 'Arial', ...o });
  /* Tagline kiri bawah: dua baris kecil, garis tipis, panah. */
  const tagline = (s, t, dark = false, x = M, y = 6.35, w = 3.2) => {
    text(s, t, { x, y, w, h: 0.42, fontSize: 10.5, color: dark ? C.accent5 : C.text1, valign: 'bottom', lineSpacingMultiple: 0.95, objectName: 'Tagline' });
    s.addShape(pres.ShapeType.line, { x, y: y + 0.52, w, h: 0, line: { color: dark ? C.accent5 : C.text1, width: 0.5 }, objectName: 'Garis tagline' });
    s.addShape(pres.ShapeType.line, { x, y: y + 0.72, w: 0.42, h: 0, line: { color: dark ? C.accent5 : C.text1, width: 0.75, endArrowType: 'arrow' }, objectName: 'Panah tagline' });
  };
  /* Motif kotak piksel: pola baris string, tiap huruf = warna, '.' = kosong. */
  const pixels = (s, x, y, cell, rows, name) => {
    const col = { d: C.text2, e: C.accent1, m: C.accent3, p: C.accent2, w: C.background1 };
    rows.forEach((r, ri) =>
      [...r].forEach((ch, ci) => {
        if (ch === '.') return;
        s.addShape(pres.ShapeType.rect, { x: x + ci * cell, y: y + ri * cell, w: cell, h: cell, fill: { color: col[ch] }, line: { type: 'none' }, objectName: `${name} ${ri}-${ci}` });
      })
    );
  };
  /* Angka besar tipis dengan label kecil (gaya skor). */
  const bigNum = (s, value, label, x, y, color, w = 1.8, size = 60) => {
    text(s, value, { x, y, w, h: 0.95, fontSize: size, color, charSpacing: -2, valign: 'bottom', objectName: 'Angka ' + label });
    text(s, label, { x, y: y + 1.0, w, h: 0.5, fontSize: 11, color: C.accent4, valign: 'top', objectName: 'Label ' + label });
  };
  const shot = (s, file, x, y, w, h, name) => {
    s.addShape(pres.ShapeType.rect, { x: x - 0.08, y: y - 0.08, w: w + 0.16, h: h + 0.16, fill: { color: C.background1 }, line: { type: 'none' }, shadow: { type: 'outer', color: '06392D', opacity: 0.22, blur: 18, offset: 6, angle: 90 }, objectName: name + ' bingkai' });
    s.addImage({ path: IMG(file), x, y, w, h, objectName: name });
  };

  /* ═════════ 1 — Sampul ═════════ */
  pres.addSection({ title: 'Pembuka' });
  let s = pres.addSlide({ masterName: 'Sampul', sectionTitle: 'Pembuka' });
  text(s, 'ANGEL 2026', { x: W - M - 1.4, y: 0.4, w: 1.4, h: 0.3, fontSize: 10, align: 'center', valign: 'middle', color: C.text1, fill: { color: C.background1 }, objectName: 'Pil acara' });
  text(s, [
    { text: 'Penilaian yang', options: { breakLine: true } },
    { text: 'dibaca.', options: { color: C.accent1 } },
  ], { x: M - 0.05, y: 3.25, w: 8.6, h: 3.4, fontSize: 92, color: C.text2, charSpacing: -4, lineSpacingMultiple: 0.86, valign: 'bottom', objectName: 'Judul sampul' });
  text(s, 'KerjaKitaAI membaca hasil penilaian kinerja, lalu menjadikannya keputusan pengembangan.', { x: 9.25, y: 5.05, w: 3.5, h: 1.1, fontSize: 17, color: C.text1, valign: 'bottom', objectName: 'Subjudul sampul' });
  s.addShape(pres.ShapeType.line, { x: 9.25, y: 6.32, w: W - 9.25, h: 0, line: { color: C.text1, width: 0.5 }, objectName: 'Garis sampul' });
  s.addShape(pres.ShapeType.line, { x: 9.25, y: 6.6, w: 0.45, h: 0, line: { color: C.text1, width: 0.75, endArrowType: 'arrow' }, objectName: 'Panah sampul' });
  text(s, 'Track AI · 1 Desember 2026', { x: M, y: 6.85, w: 4, h: 0.3, fontSize: 10, color: C.accent4, objectName: 'Tanggal' });
  s.addNotes('0:20 — Sapa juri. Jangan jelaskan produk dulu. Kalimat pembuka: "Saya ingin menceritakan seseorang bernama Budi."');

  /* ═════════ 2 — Kenalkan Budi ═════════ */
  pres.addSection({ title: 'Cerita Budi' });
  s = pres.addSlide({ masterName: 'Terang', sectionTitle: 'Cerita Budi' });
  title(s, [['Kenalkan Budi.', ''], ['', 'Satu karyawan, satu semester.']]);
  text(s, 'Budi Santoso, Business Development. Semester 2 2026 baru selesai, dan hasil penilaian 360-nya sudah terkumpul.', { x: M, y: 2.95, w: 5.6, h: 0.8, fontSize: 15, color: C.accent4, objectName: 'Konteks' });
  bigNum(s, '04', 'indikator kinerja', M, 3.95, C.text1);
  bigNum(s, '03', 'sudut pandang penilai', M + 2.0, 3.95, C.text1);
  bigNum(s, '36', 'komentar tertulis', M + 4.0, 3.95, C.accent1);
  s.addShape(pres.ShapeType.rect, { x: 9.65, y: 2.95, w: 2.6, h: 2.6, fill: { color: C.accent1 }, line: { type: 'none' }, objectName: 'Avatar Budi' });
  text(s, 'B', { x: 9.65, y: 2.95, w: 2.6, h: 2.6, fontSize: 120, align: 'center', valign: 'middle', color: C.background1, objectName: 'Inisial Budi' });
  pixels(s, 9.0, 2.3, 0.65, ['p.....', '......', '......', 'm.....', '.....m', '....pd'], 'Piksel Budi');
  tagline(s, 'Budi tokoh fiktif dari data demo.\nAngka dan kutipan berasal dari data itu.');
  s.addNotes('0:45 — Budi adalah salah satu karyawan di data demo kami. Semesternya baru selesai; penilaian 360 sudah terkumpul dari atasan, rekan, dan dirinya sendiri, termasuk 36 komentar tertulis. Sejauh ini semuanya normal.');

  /* ═════════ 3 — Konflik ═════════ */
  s = pres.addSlide({ masterName: 'Terang', sectionTitle: 'Cerita Budi' });
  title(s, [['Atasan memberi 2.', ''], ['Rekan memberi ', '4.']]);
  text(s, 'Komunikasi klien · Semester 2 2026 · skala 1–5', { x: M, y: 2.85, w: 6, h: 0.35, fontSize: 13, color: C.accent4, objectName: 'Subjudul' });
  text(s, 'Penilai', { x: M, y: 3.6, w: 2, h: 0.3, fontSize: 12, color: C.text1, objectName: 'Label penilai' });
  bigNum(s, '2,0', 'atasan', M, 3.95, C.text1, 1.9, 66);
  bigNum(s, '4,0', 'rekan', M + 2.0, 3.95, C.text1, 1.9, 66);
  bigNum(s, '3,0', 'diri sendiri', M + 4.0, 3.95, C.text1, 1.9, 66);
  s.addShape(pres.ShapeType.line, { x: 6.85, y: 3.65, w: 0, h: 1.85, line: { color: C.accent3, width: 0.75 }, objectName: 'Pemisah' });
  text(s, 'Rata-rata di Excel', { x: 7.25, y: 3.6, w: 3, h: 0.3, fontSize: 12, color: C.accent1, objectName: 'Label rata-rata' });
  bigNum(s, '3,0', 'terlihat biasa saja', 7.25, 3.95, C.accent1, 2.2, 66);
  pixels(s, 11.08, 5.3, 0.55, ['...e', '..mp', '.p.d'], 'Piksel konflik');
  tagline(s, 'Rata-rata menyembunyikan\nceritanya.');
  s.addNotes('0:50 — Ini konfliknya. Untuk Komunikasi klien, atasan memberi 2, rekan memberi 4, Budi memberi dirinya 3. Di spreadsheet, tiga angka ini dirata-rata menjadi 3,0. Terlihat biasa saja. Tidak ada yang bertanya kenapa atasan dan rekan melihat Budi begitu berbeda. Jeda di kalimat terakhir.');

  /* ═════════ 4 — Diarsipkan ═════════ */
  s = pres.addSlide({ masterName: 'Terang', sectionTitle: 'Cerita Budi' });
  s.addImage({ path: IMG('bg-dark.png'), x: 8.45, y: 0, w: W - 8.45, h: 7.5, sizing: { type: 'cover', w: W - 8.45, h: 7.5 }, objectName: 'Panel gelap' });
  s.addShape(pres.ShapeType.rect, { x: W - M - 0.5, y: 0.4, w: 0.5, h: 0.28, fill: { color: C.accent2 }, line: { type: 'none' }, objectName: 'Pil di panel' });
  s.slideNumber = num(false);
  title(s, [['Lalu angka 3,0 itu', ''], ['', 'diarsipkan.']]);
  const rows4 = [['Skor masuk arsip', 'satu angka per indikator'], ['Komentar tertulis tidak dibaca', '36 komentar tentang Budi'], ['Budi tidak mendapat rencana', 'tidak ada arah perbaikan'], ['Semester depan terulang', 'penilaian lagi, angka lagi, arsip lagi']];
  rows4.forEach(([head, sub], i) => {
    const y = 3.0 + i * 0.78;
    s.addShape(pres.ShapeType.line, { x: M, y, w: 7.2, h: 0, line: { color: C.accent3, width: 0.5 }, objectName: 'Garis ' + (i + 1) });
    s.addShape(pres.ShapeType.line, { x: M, y: y + 0.38, w: 0.3, h: 0, line: { color: C.accent1, width: 0.75, endArrowType: 'arrow' }, objectName: 'Panah ' + (i + 1) });
    text(s, [
      { text: head, options: { color: C.text1 } },
      { text: '   ' + sub, options: { color: C.accent4, fontSize: 13 } },
    ], { x: M + 0.5, y: y + 0.12, w: 6.7, h: 0.52, fontSize: 18, valign: 'middle', objectName: 'Baris ' + (i + 1) });
  });
  text(s, '244', { x: 9.0, y: 2.0, w: 3.8, h: 1.6, fontSize: 104, color: C.background1, charSpacing: -4, valign: 'bottom', objectName: 'Angka 244' });
  text(s, 'kutipan umpan balik untuk hanya 8 orang dalam 2 periode.', { x: 9.05, y: 3.8, w: 3.6, h: 0.9, fontSize: 16, color: C.background1, objectName: 'Arti 244' });
  text(s, 'Siapa yang sempat membacanya?', { x: 9.05, y: 4.85, w: 3.6, h: 0.9, fontSize: 22, color: C.accent5, objectName: 'Pertanyaan' });
  text(s, 'Data demo KerjaKitaAI', { x: 9.05, y: 6.8, w: 3.6, h: 0.3, fontSize: 10, color: C.accent5, objectName: 'Sumber' });
  s.addNotes('0:50 — Ini yang terjadi hari ini, bukan hanya pada Budi. Skor diarsipkan, komentar tertulis tidak dibaca, Budi tidak mendapat rencana, dan semester depan terulang. Di data demo kami saja ada 244 kutipan untuk 8 orang. Bayangkan perusahaan dengan ratusan karyawan. Tanyakan ke juri: siapa yang sempat membacanya?');

  /* ═════════ 5 — Titik balik ═════════ */
  pres.addSection({ title: 'Dengan KerjaKitaAI' });
  s = pres.addSlide({ masterName: 'Gelap', sectionTitle: 'Dengan KerjaKitaAI' });
  s.addImage({ path: IMG('panel-mint.png'), x: 6.75, y: 0, w: W - 6.75, h: 7.5, sizing: { type: 'cover', w: W - 6.75, h: 7.5 }, objectName: 'Panel gradasi' });
  s.addImage({ path: IMG('dots.png'), x: 0, y: 4.6, w: 4.4, h: 2.9, transparency: 30, objectName: 'Titik-titik' });
  s.addShape(pres.ShapeType.rect, { x: W - M - 0.5, y: 0.4, w: 0.5, h: 0.28, fill: { color: C.text2 }, line: { type: 'none' }, objectName: 'Pil di panel' });
  s.slideNumber = num(true);
  title(s, [['Sebelum HR', ''], ['bertanya, ', 'Budi'], ['', 'sudah ditandai.']], true);
  text(s, 'Begitu hasil 360 diunggah, KerjaKitaAI membaca semuanya, menandai siapa yang perlu ditinjau, dan menjelaskan alasannya.', { x: M, y: 3.4, w: 5.4, h: 1.3, fontSize: 16, color: C.accent5, objectName: 'Penjelasan' });
  shot(s, 'budi-ditandai.png', 7.35, 2.05, 5.4, 5.4 / 1.788, 'Layar Budi ditandai');
  text(s, 'Tangkapan layar asli aplikasi, data demo', { x: 7.35, y: 5.25, w: 5.4, h: 0.3, fontSize: 10, color: C.text2, objectName: 'Keterangan layar' });
  s.addNotes('0:50 — Titik balik. Sekarang dengan KerjaKitaAI: begitu data diunggah, sistem membaca semuanya dan menandai Budi, dengan alasannya, sebelum HR bertanya. Ini layar asli aplikasi kami. Kalimat kunci: GPT menunggu kamu bertanya; KerjaKitaAI bekerja sebelum kamu bertanya.');

  /* ═════════ 6 — Bukti ═════════ */
  s = pres.addSlide({ masterName: 'Terang', sectionTitle: 'Dengan KerjaKitaAI' });
  title(s, [['Buktinya bercerita', ''], ['', 'lain.']]);
  text(s, 'HR bertanya ke asisten. Asisten menemukan 20 kutipan tentang Komunikasi klien, lengkap dengan peran penilainya.', { x: 7.4, y: 1.05, w: 5.33, h: 1.0, fontSize: 14, color: C.accent4, objectName: 'Konteks asisten' });
  const cols6 = [
    ['Kata atasan', ['Janji check-in mingguan dengan klien terlewat dua kali.', 'Email klien dibalas dua hari kemudian tanpa penjelasan.', 'Follow-up penawaran tidak tercatat, klien menunggu tanpa kabar.']],
    ['Kata rekan kerja', ['Klien memuji respons yang cepat dan solutif.', 'Penjelasan ke klien mudah dipahami, tidak bertele-tele.', 'Penawaran dijelaskan dengan sabar sampai klien paham.']],
  ];
  cols6.forEach(([head, quotes], i) => {
    const x = M + i * 6.17;
    text(s, head, { x, y: 2.85, w: 5.9, h: 0.35, fontSize: 13, color: i ? C.accent1 : C.text1, objectName: 'Judul ' + head });
    quotes.forEach((q, k) => {
      const y = 3.3 + k * 0.78;
      s.addShape(pres.ShapeType.rect, { x, y, w: 5.97, h: 0.66, fill: { color: i ? C.accent2 : C.background1 }, line: { type: 'none' }, objectName: `Kotak ${head} ${k + 1}` });
      text(s, [
        { text: '0' + (k + 1) + '   ', options: { color: C.accent4, fontSize: 11 } },
        { text: q, options: { color: C.text1 } },
      ], { x: x + 0.2, y, w: 5.6, h: 0.66, fontSize: 15, valign: 'middle', objectName: `Kutipan ${head} ${k + 1}` });
    });
  });
  text(s, [
    { text: 'Polanya: ', options: { color: C.accent1 } },
    { text: 'klien puas saat dilayani, tapi follow-up sering tidak tercatat. Itu yang perlu diklarifikasi, bukan langsung dinilai.', options: { color: C.text1 } },
  ], { x: M, y: 5.75, w: 12.1, h: 0.5, fontSize: 17, objectName: 'Pola' });
  text(s, 'Kutipan asli dari data demo. Nama penilai disembunyikan; hanya perannya yang tampil.', { x: M, y: 6.85, w: 9, h: 0.3, fontSize: 10, color: C.accent4, objectName: 'Sumber kutipan' });
  s.addNotes('0:55 — HR bertanya ke asisten: bukti apa yang mendukung Komunikasi klien Budi? Asisten menemukan 20 kutipan, lengkap dengan peran penilai. Atasan melihat follow-up yang terlewat; rekan melihat klien yang puas. Dua-duanya benar. Masalahnya bukan kemampuan bicara Budi, tapi follow-up yang tidak tercatat. Angka 3,0 tidak pernah bisa menunjukkan ini.');

  /* ═════════ 7 — Klarifikasi dulu ═════════ */
  s = pres.addSlide({ masterName: 'Terang', sectionTitle: 'Dengan KerjaKitaAI' });
  title(s, [['Klarifikasi dulu,', ''], ['', 'baru putuskan.']]);
  s.addShape(pres.ShapeType.rect, { x: 7.0, y: 1.0, w: 5.73, h: 3.15, fill: { color: C.accent2 }, line: { type: 'none' }, objectName: 'Panel layar' });
  shot(s, 'budi-klarifikasi.png', 7.3, 1.3, 5.13, 5.13 / 1.879, 'Layar klarifikasi Budi');
  const steps7 = [['01', 'Klarifikasi perbedaan penilai', 'Atasan, rekan, dan Budi membahasnya dengan bukti di meja.'], ['02', 'Sepakati rencana pengembangan', 'Rencana menjawab penyebabnya, bukan skornya.'], ['03', 'Pantau periode berikutnya', 'Data baru dibaca terhadap rencana: apakah gap-nya tertutup?']];
  steps7.forEach(([n, head, body], i) => {
    const x = M + i * 4.1;
    text(s, n, { x, y: 4.55, w: 1, h: 0.3, fontSize: 10, color: C.accent4, objectName: 'Nomor ' + n });
    text(s, head, { x, y: 4.85, w: 3.7, h: 0.85, fontSize: 21, color: C.text1, lineSpacingMultiple: 0.92, valign: 'top', objectName: 'Langkah ' + n });
    s.addShape(pres.ShapeType.line, { x, y: 5.78, w: 3.7, h: 0, line: { color: C.text1, width: 0.5 }, objectName: 'Garis ' + n });
    text(s, body, { x, y: 5.88, w: 3.7, h: 0.6, fontSize: 12, color: C.accent4, valign: 'top', objectName: 'Isi ' + n });
  });
  text(s, '“Bahan diskusi pengembangan, bukan dasar promosi atau sanksi.” — tertulis di profil karyawan', { x: M, y: 6.85, w: 10, h: 0.3, fontSize: 10, color: C.accent1, objectName: 'Kalimat penjaga' });
  s.addNotes('0:50 — Di profil Budi, perbedaan penilai tidak dirata-rata; ditandai untuk diklarifikasi. HR mengklarifikasi dulu, lalu menyepakati rencana yang menjawab penyebabnya, dan periode berikutnya sistem membaca data baru terhadap rencana itu. Kalimat di bawah tertulis di aplikasi: ini bahan diskusi pengembangan, bukan dasar promosi atau sanksi. AI tidak memutuskan; HR yang memutuskan.');

  /* ═════════ 8 — Kenapa berhasil ═════════ */
  pres.addSection({ title: 'Kenapa berhasil' });
  s = pres.addSlide({ masterName: 'Terang', sectionTitle: 'Kenapa berhasil' });
  title(s, [['AI biasa menunggu', ''], ['ditanya. ', 'KerjaKitaAI'], ['', 'tidak.']]);
  const why = [['Bekerja sebelum ditanya', 'data baru dibaca otomatis'], ['Setiap kesimpulan ada buktinya', 'rumus dan kutipan asli terlihat'], ['Aman untuk orangnya', 'penilai anonim, HR yang memutuskan']];
  why.forEach(([head, sub], i) => {
    const y = 4.0 + i * 0.66;
    s.addShape(pres.ShapeType.line, { x: M, y: y + 0.25, w: 0.3, h: 0, line: { color: C.accent1, width: 0.75, endArrowType: 'arrow' }, objectName: 'Panah alasan ' + (i + 1) });
    text(s, [{ text: head, options: { color: C.text1 } }, { text: '   ' + sub, options: { color: C.accent4, fontSize: 12 } }], { x: M + 0.5, y, w: 6.4, h: 0.5, fontSize: 16, valign: 'middle', objectName: 'Alasan ' + (i + 1) });
  });
  const venn = [['Bekerja sebelum\nditanya', 8.85, 1.15, C.accent2], ['Ada\nbuktinya', 7.45, 3.35, C.accent3], ['Aman untuk\norangnya', 10.15, 3.35, C.accent5]];
  venn.forEach(([label, x, y, fill], i) => {
    s.addShape(pres.ShapeType.ellipse, { x, y, w: 3.0, h: 3.0, fill: { color: fill, transparency: 25 }, line: { type: 'none' }, objectName: 'Lingkaran ' + (i + 1) });
  });
  text(s, 'Bekerja sebelum\nditanya', { x: 8.85, y: 1.55, w: 3.0, h: 0.8, fontSize: 15, align: 'center', color: C.text1, objectName: 'Label lingkaran 1' });
  text(s, 'Ada\nbuktinya', { x: 7.6, y: 4.75, w: 1.9, h: 0.8, fontSize: 15, align: 'center', color: C.text1, objectName: 'Label lingkaran 2' });
  text(s, 'Aman untuk\norangnya', { x: 11.0, y: 4.75, w: 2.0, h: 0.8, fontSize: 15, align: 'center', color: C.text1, objectName: 'Label lingkaran 3' });
  text(s, 'KerjaKitaAI', { x: 9.35, y: 3.75, w: 2.0, h: 0.4, fontSize: 14, bold: true, align: 'center', color: C.text2, objectName: 'Label irisan' });
  s.addNotes('0:45 — Modelnya AI umum; bedanya apa yang mengelilinginya. Satu: bekerja sebelum ditanya. Dua: setiap kesimpulan ada buktinya, jadi bisa dipakai untuk keputusan. Tiga: aman untuk orangnya, karena di produk HR kepercayaan adalah segalanya. KerjaKitaAI ada di irisan ketiganya.');

  /* ═════════ 9 — Model bisnis ═════════ */
  pres.addSection({ title: 'Bisnis' });
  s = pres.addSlide({ masterName: 'Terang', sectionTitle: 'Bisnis' });
  title(s, [['SaaS sederhana.', ''], ['', 'Mulai dari Excel.']]);
  const cards9 = [
    ['Mulai', 'Unggah Excel', 'Hasil 360 yang sudah ada. Tanpa integrasi, tanpa instalasi.', C.background1, C.text1],
    ['Bayar', 'Berlangganan', 'Satu aplikasi untuk banyak perusahaan; pembaruan untuk semua sekaligus.', C.background1, C.text1],
    ['Pembeli', 'Tim HR', 'Yang sudah menjalankan 360: datanya ada, waktu membacanya belum.', C.accent2, C.accent1],
  ];
  cards9.forEach(([k, head, body, fill, headColor], i) => {
    const x = M + i * 4.1;
    s.addShape(pres.ShapeType.rect, { x, y: 3.3, w: 3.9, h: 2.65, fill: { color: fill }, line: { type: 'none' }, objectName: 'Kartu ' + head });
    text(s, k, { x: x + 0.3, y: 3.5, w: 3.3, h: 0.3, fontSize: 10, color: C.accent4, objectName: 'Label ' + head });
    text(s, head, { x: x + 0.3, y: 3.85, w: 3.3, h: 0.7, fontSize: 30, color: headColor, charSpacing: -1, objectName: 'Judul ' + head });
    text(s, body, { x: x + 0.3, y: 4.6, w: 3.3, h: 0.9, fontSize: 13, color: C.accent4, valign: 'top', objectName: 'Isi ' + head });
    s.addShape(pres.ShapeType.line, { x: x + 0.3, y: 5.65, w: 0.42, h: 0, line: { color: C.text1, width: 0.75, endArrowType: 'arrow' }, objectName: 'Panah ' + head });
  });
  text(s, 'Prototipe saat ini melayani satu perusahaan; multi-perusahaan ada di roadmap.', { x: M, y: 6.85, w: 9, h: 0.3, fontSize: 10, color: C.accent4, objectName: 'Catatan prototipe' });
  s.addNotes('0:45 — Model bisnis kami SaaS. Perusahaan mulai dari file yang sudah mereka punya, tanpa integrasi. Berlangganan, satu aplikasi untuk banyak perusahaan. Pembelinya tim HR yang sudah menjalankan 360: datanya sudah ada, yang belum ada adalah waktu untuk membacanya. Jangan sebut harga; bila ditanya, jawab lisan.');

  /* ═════════ 10 — Sudah berjalan ═════════ */
  s = pres.addSlide({ masterName: 'Terang', sectionTitle: 'Bisnis' });
  title(s, [['Sudah berjalan.', ''], ['', 'Siap diuji.']]);
  text(s, '4 hari', { x: 8.6, y: 0.95, w: 4.13, h: 1.25, fontSize: 80, color: C.accent1, align: 'right', charSpacing: -3, valign: 'bottom', objectName: 'Angka 4 hari' });
  text(s, 'membangun aplikasi di cerita ini\n(repo dimulai 27 November 2026) · 225 tes otomatis lulus', { x: 7.6, y: 2.25, w: 5.13, h: 0.6, fontSize: 11, color: C.accent4, align: 'right', objectName: 'Arti 4 hari' });
  const stairs = [['Hari ini', 'Aplikasi berjalan dengan data demo', 1.25, C.background1, C.text1], ['Desember 2026', 'Demo Day', 1.95, C.accent2, C.text1], ['Berikutnya', 'Pilot bersama problem owner', 2.65, C.accent3, C.text1], ['Kemudian', 'Banyak perusahaan, satu aplikasi', 3.35, C.accent1, C.background1]];
  stairs.forEach(([when, what, h, fill, color], i) => {
    const x = M + i * 2.62;
    const y = 7.5 - h;
    s.addShape(pres.ShapeType.rect, { x, y, w: 2.5, h, fill: { color: fill }, line: { type: 'none' }, objectName: 'Tangga ' + when });
    text(s, [{ text: when, options: { fontSize: 10, color: i === 3 ? C.accent5 : C.accent4, breakLine: true } }, { text: what, options: { fontSize: 14, color } }], { x: x + 0.18, y: y + 0.15, w: 2.15, h: 0.9, valign: 'top', objectName: 'Isi ' + when });
  });
  pixels(s, 11.4, 5.1, 0.45, ['..p', '.md', 'e.p', 'pd.', 'm.e'], 'Piksel tangga');
  s.addNotes('0:45 — Ini bukan konsep. Aplikasi yang Anda lihat sudah berjalan, dibangun dalam 4 hari, dengan 225 tes otomatis. Berikutnya Demo Day, lalu pilot satu periode penilaian bersama problem owner, dengan metrik yang kami tetapkan bersama. Setelah itu: banyak perusahaan, satu aplikasi.');

  /* ═════════ 11 — Penutup ═════════ */
  pres.addSection({ title: 'Penutup' });
  s = pres.addSlide({ masterName: 'Gelap', sectionTitle: 'Penutup' });
  s.addImage({ path: IMG('bg-dark.png'), x: 0, y: 0, w: W, h: 7.5, objectName: 'Latar gradasi' });
  s.addImage({ path: IMG('dots.png'), x: 0, y: 4.4, w: 4.6, h: 3.1, transparency: 35, objectName: 'Titik-titik' });
  s.addShape(pres.ShapeType.rect, { x: M, y: 0.42, w: 0.24, h: 0.24, fill: { color: C.accent2 }, line: { type: 'none' }, objectName: 'Logo' });
  text(s, 'K', { x: M, y: 0.42, w: 0.24, h: 0.24, align: 'center', valign: 'middle', fontSize: 10, bold: true, color: C.accent1, objectName: 'Logo huruf' });
  text(s, 'KerjaKitaAI', { x: M + 0.32, y: 0.39, w: 2.5, h: 0.3, fontSize: 12, color: C.background1, valign: 'middle', objectName: 'Logo nama' });
  title(s, [['Budi tidak butuh angka 3,0.', ''], ['', 'Ia butuh seseorang yang'], ['', 'membaca ceritanya.']], true);
  s.addShape(pres.ShapeType.line, { x: 5.4, y: 5.15, w: W - 5.4, h: 0, line: { color: C.accent5, width: 0.5 }, objectName: 'Garis penutup' });
  text(s, 'GPT menunggu kamu bertanya.', { x: 5.4, y: 5.3, w: 7.33, h: 0.4, fontSize: 16, color: C.accent5, objectName: 'Pitch 1' });
  text(s, 'KerjaKitaAI bekerja sebelum kamu bertanya.', { x: 5.4, y: 5.7, w: 7.33, h: 0.7, fontSize: 28, color: C.background1, charSpacing: -1, objectName: 'Pitch 2' });
  text(s, 'Terima kasih · Tanya jawab', { x: 5.4, y: 6.75, w: 7.33, h: 0.35, fontSize: 12, color: C.accent5, objectName: 'Terima kasih' });
  s.addNotes('0:30 — Kembali ke Budi. Ia tidak butuh angka 3,0; ia butuh seseorang yang membaca ceritanya. Itu yang dilakukan KerjaKitaAI, untuk setiap karyawan, sebelum HR bertanya. Terima kasih. Buka tanya jawab (±5 menit).');

  await pres.writeFile({ fileName: OUT });
  const { applyTheme } = require(APPLY_THEME);
  await applyTheme(OUT, THEME);
  console.log('wrote', OUT);
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
