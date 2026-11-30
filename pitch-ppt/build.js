/* Deck pitch KerjaKitaAI — ANGEL Innovation Hackathon 2026 (1 Desember 2026).
   Cerita satu karyawan demo (Budi) dari masalah sampai solusi. Semua angka dan
   kutipan berasal dari data demo aplikasi; gambar layar adalah tangkapan asli.
   Jalankan: npm install && npm run build  →  KerjaKitaAI-Pitch-ANGEL-2026.pptx */
const path = require('path');
const pptxgen = require('pptxgenjs');
const React = require('react');
const { renderToStaticMarkup } = require('react-dom/server');
const sharp = require('sharp');
const Fi = require('react-icons/fi');

const APPLY_THEME =
  process.env.APPLY_THEME ||
  '/root/.claude/skills/synced/2a6e5433-8924-46a1-8e75-81311b081d16_8cdcc2b0-e791-4f1e-b8b8-10c40474ce6d/pptx/scripts/apply_theme.js';
const OUT = path.join(__dirname, 'KerjaKitaAI-Pitch-ANGEL-2026.pptx');
const IMG = (f) => path.join(__dirname, 'images', f);

/* Emerald dari brand aplikasi (static/app.css, Emerald Theme). */
const THEME = {
  name: 'KerjaKitaAI Emerald',
  headFontFace: 'Cambria',
  bodyFontFace: 'Calibri',
  colors: {
    dk1: '172B25', // teks
    lt1: 'FFFFFF',
    dk2: '064C3C', // latar gelap
    lt2: 'E6F3EE', // tint mint
    accent1: '08785E', // emerald brand
    accent2: '0E9E7C',
    accent3: 'D9902B', // amber: konflik / rata-rata
    accent4: '5B6F68', // teks redup
    accent5: 'BFE3D5',
    accent6: 'B5432F',
    hlink: '08785E',
    folHlink: '064C3C',
  },
};
const HEX = THEME.colors;

async function icon(Comp, hex, size = 256) {
  const svg = renderToStaticMarkup(
    React.createElement(Comp, { color: '#' + hex, size: String(size) })
  );
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return 'image/png;base64,' + buf.toString('base64');
}

const shadow = () => ({
  type: 'outer',
  color: '0B3B2E',
  opacity: 0.16,
  blur: 14,
  offset: 4,
  angle: 90,
});

async function main() {
  if (!require('fs').existsSync(APPLY_THEME)) {
    throw new Error('apply_theme.js tidak ditemukan. Set APPLY_THEME ke path skrip itu; tanpa langkah tema, warna deck jatuh ke palet bawaan Office. File .pptx yang sudah ada di repo tetap bisa dipakai.');
  }
  const pres = new pptxgen();
  pres.layout = 'LAYOUT_WIDE'; // 13.333 x 7.5 in
  pres.title = 'KerjaKitaAI — Pitch ANGEL Innovation Hackathon 2026';
  pres.author = 'Tim KerjaKitaAI';
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  const C = pres.SchemeColor;

  const W = 13.333;
  const M = 0.7; // margin

  /* ── Layouts ─────────────────────────────────────────────── */
  pres.defineSlideMaster({
    title: 'Sampul',
    background: { color: C.text2 },
    objects: [
      { placeholder: { options: { name: 'kicker', type: 'body', x: M, y: 2.0, w: 7.6, h: 0.45, fontSize: 13, bold: true, charSpacing: 3, color: C.accent5, margin: 0 }, text: '' } },
      { placeholder: { options: { name: 'title', type: 'title', x: M, y: 2.5, w: 7.8, h: 1.5, fontFace: THEME.headFontFace, fontSize: 66, bold: true, color: C.background1, margin: 0, valign: 'top' }, text: '' } },
      { placeholder: { options: { name: 'body', type: 'body', x: M, y: 4.05, w: 7.6, h: 1.1, fontSize: 24, color: C.background1, margin: 0, valign: 'top' }, text: '' } },
    ],
  });
  pres.defineSlideMaster({
    title: 'Konten',
    background: { color: C.background1 },
    margin: [0.5, M, 0.6, M],
    objects: [
      { placeholder: { options: { name: 'title', type: 'title', x: M, y: 0.45, w: W - 2 * M, h: 0.95, fontFace: THEME.headFontFace, fontSize: 36, bold: true, color: C.text1, margin: 0, valign: 'middle' }, text: '' } },
      { text: { text: 'KerjaKitaAI · ANGEL Innovation Hackathon 2026', options: { x: M, y: 7.0, w: 6, h: 0.3, fontSize: 10, color: C.accent4, margin: 0 } } },
    ],
    slideNumber: { x: W - M - 0.6, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: C.accent4, align: 'right' },
  });
  pres.defineSlideMaster({
    title: 'Gelap',
    background: { color: C.text2 },
    objects: [
      { placeholder: { options: { name: 'title', type: 'title', x: M, y: 0.45, w: W - 2 * M, h: 0.95, fontFace: THEME.headFontFace, fontSize: 36, bold: true, color: C.background1, margin: 0, valign: 'middle' }, text: '' } },
      { text: { text: 'KerjaKitaAI · ANGEL Innovation Hackathon 2026', options: { x: M, y: 7.0, w: 6, h: 0.3, fontSize: 10, color: C.accent5, margin: 0 } } },
    ],
    slideNumber: { x: W - M - 0.6, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: C.accent5, align: 'right' },
  });

  /* ── Icons ───────────────────────────────────────────────── */
  const ic = {
    calendar: await icon(Fi.FiCalendar, 'FFFFFF'),
    users: await icon(Fi.FiUsers, 'FFFFFF'),
    message: await icon(Fi.FiMessageSquare, 'FFFFFF'),
    archive: await icon(Fi.FiArchive, HEX.accent4),
    eyeOff: await icon(Fi.FiEyeOff, HEX.accent4),
    xCircle: await icon(Fi.FiXCircle, HEX.accent4),
    repeat: await icon(Fi.FiRepeat, HEX.accent4),
    zap: await icon(Fi.FiZap, 'FFFFFF'),
    search: await icon(Fi.FiSearch, 'FFFFFF'),
    shield: await icon(Fi.FiShield, 'FFFFFF'),
    upload: await icon(Fi.FiUpload, 'FFFFFF'),
    refresh: await icon(Fi.FiRefreshCw, 'FFFFFF'),
    briefcase: await icon(Fi.FiBriefcase, 'FFFFFF'),
    down: await icon(Fi.FiArrowDown, HEX.accent1),
    right: await icon(Fi.FiArrowRight, HEX.accent3),
  };

  /* Ikon dalam lingkaran berwarna (motif deck). */
  const iconDot = (slide, img, x, y, d, fill, name) => {
    slide.addShape(pres.ShapeType.ellipse, { x, y, w: d, h: d, fill: { color: fill }, line: { type: 'none' }, objectName: name + ' lingkaran' });
    const p = d * 0.27;
    slide.addImage({ data: img, x: x + p, y: y + p, w: d - 2 * p, h: d - 2 * p, objectName: name + ' ikon' });
  };
  /* Avatar "B" — tokoh cerita. */
  const avatar = (slide, x, y, d, fill, ink, size) => {
    slide.addShape(pres.ShapeType.ellipse, { x, y, w: d, h: d, fill: { color: fill }, line: { type: 'none' }, objectName: 'Avatar Budi' });
    slide.addText('B', { x, y, w: d, h: d, align: 'center', valign: 'middle', fontFace: THEME.headFontFace, fontSize: size, bold: true, color: ink, margin: 0, isTextBox: true, objectName: 'Inisial Budi' });
  };
  /* Tangkapan layar dalam bingkai putih berbayang. */
  const shot = (slide, file, x, y, w, h, name) => {
    const pad = 0.12;
    slide.addShape(pres.ShapeType.roundRect, { x: x - pad, y: y - pad, w: w + 2 * pad, h: h + 2 * pad, rectRadius: 0.12, fill: { color: C.background1 }, line: { color: C.accent5, width: 0.75 }, shadow: shadow(), objectName: name + ' bingkai' });
    slide.addImage({ path: IMG(file), x, y, w, h, objectName: name });
  };
  const caption = (slide, text, x, y, w, color = C.accent4) =>
    slide.addText(text, { x, y, w, h: 0.32, fontSize: 11, italic: true, color, margin: 0, isTextBox: true, objectName: 'Keterangan' });

  /* ═════════ 1 — Sampul ═════════ */
  pres.addSection({ title: 'Pembuka' });
  let s = pres.addSlide({ masterName: 'Sampul', sectionTitle: 'Pembuka' });
  s.addText('ANGEL INNOVATION HACKATHON 2026 · TRACK AI', { placeholder: 'kicker' });
  s.addText('KerjaKitaAI', { placeholder: 'title', align: 'left' });
  s.addText('Penilaian kinerja yang dibaca, lalu dipakai', { placeholder: 'body' });
  s.addText('1 Desember 2026', { x: M, y: 6.55, w: 4, h: 0.35, fontSize: 14, color: C.accent5, margin: 0, isTextBox: true, objectName: 'Tanggal' });
  s.addShape(pres.ShapeType.ellipse, { x: 8.7, y: 1.15, w: 5.2, h: 5.2, fill: { color: C.accent1, transparency: 35 }, line: { type: 'none' }, objectName: 'Lingkaran besar' });
  s.addShape(pres.ShapeType.ellipse, { x: 9.75, y: 2.2, w: 3.1, h: 3.1, fill: { color: C.accent2, transparency: 20 }, line: { type: 'none' }, objectName: 'Lingkaran tengah' });
  s.addShape(pres.ShapeType.ellipse, { x: 10.7, y: 3.15, w: 1.2, h: 1.2, fill: { color: C.background1 }, line: { type: 'none' }, objectName: 'Titik putih' });
  s.addNotes('0:20 — Sapa juri. Jangan jelaskan produk dulu. Kalimat pembuka: "Saya ingin menceritakan seseorang bernama Budi."');

  /* ═════════ 2 — Kenalkan Budi ═════════ */
  pres.addSection({ title: 'Cerita Budi' });
  s = pres.addSlide({ masterName: 'Konten', sectionTitle: 'Cerita Budi' });
  s.addText('Kenalkan Budi', { placeholder: 'title' });
  avatar(s, M + 0.35, 2.0, 2.7, C.background2, C.accent1, 110);
  s.addText([
    { text: 'Budi Santoso', options: { fontSize: 26, bold: true, color: C.text1, breakLine: true } },
    { text: 'Business Development', options: { fontSize: 16, color: C.accent4 } },
  ], { x: M, y: 4.95, w: 3.4, h: 0.95, align: 'center', margin: 0, isTextBox: true, objectName: 'Nama Budi' });
  const rows2 = [
    [ic.calendar, 'Semester 2 2026 baru selesai', 'Hasil penilaian 360 untuk 4 indikator kinerja sudah terkumpul.'],
    [ic.users, 'Tiga sudut pandang', 'Atasan, rekan kerja, dan Budi sendiri. Penilai anonim, hanya perannya yang tercatat.'],
    [ic.message, '36 komentar tertulis', 'Tentang cara Budi bekerja selama dua semester.'],
  ];
  rows2.forEach(([img, head, body], i) => {
    const y = 2.0 + i * 1.5;
    iconDot(s, img, 5.0, y, 0.8, C.accent1, 'Poin ' + (i + 1));
    s.addText([
      { text: head, options: { fontSize: 20, bold: true, color: C.text1, breakLine: true } },
      { text: body, options: { fontSize: 16, color: C.accent4 } },
    ], { x: 6.1, y: y - 0.1, w: 6.5, h: 1.05, valign: 'top', margin: 0, isTextBox: true, objectName: 'Teks poin ' + (i + 1) });
  });
  caption(s, 'Budi adalah karakter fiktif dari data demo KerjaKitaAI. Semua angka dan kutipan dalam cerita ini berasal dari data itu.', M, 6.4, 11.9);
  s.addNotes('0:45 — Budi adalah salah satu karyawan di data demo kami. Semesternya baru selesai; penilaian 360 sudah terkumpul dari atasan, rekan, dan dirinya sendiri, termasuk 36 komentar tertulis. Sejauh ini semuanya normal.');

  /* ═════════ 3 — Konflik ═════════ */
  s = pres.addSlide({ masterName: 'Konten', sectionTitle: 'Cerita Budi' });
  s.addText('Atasan memberi 2. Rekan memberi 4', { placeholder: 'title' });
  s.addText('Indikator Komunikasi klien · Semester 2 2026 · skala 1–5', { x: M, y: 1.4, w: 11.9, h: 0.4, fontSize: 16, color: C.accent4, margin: 0, isTextBox: true, objectName: 'Subjudul' });
  const scores = [['Atasan', '2,0'], ['Rekan', '4,0'], ['Diri sendiri', '3,0']];
  scores.forEach(([who, val], i) => {
    const x = M + i * 2.75;
    s.addShape(pres.ShapeType.roundRect, { x, y: 2.2, w: 2.45, h: 2.6, rectRadius: 0.15, fill: { color: C.background2 }, line: { type: 'none' }, objectName: 'Kartu ' + who });
    s.addText(who, { x, y: 2.45, w: 2.45, h: 0.45, align: 'center', fontSize: 18, color: C.accent4, margin: 0, isTextBox: true, objectName: 'Label ' + who });
    s.addText(val, { x, y: 3.0, w: 2.45, h: 1.3, align: 'center', valign: 'middle', fontFace: THEME.headFontFace, fontSize: 66, bold: true, color: C.text1, margin: 0, isTextBox: true, objectName: 'Nilai ' + who });
  });
  s.addImage({ data: ic.right, x: 8.95, y: 3.15, w: 0.7, h: 0.7, objectName: 'Panah ke rata-rata' });
  s.addShape(pres.ShapeType.roundRect, { x: 9.85, y: 2.2, w: 2.78, h: 2.6, rectRadius: 0.15, fill: { color: C.accent3 }, line: { type: 'none' }, objectName: 'Kartu rata-rata' });
  s.addText('Rata-rata di Excel', { x: 9.85, y: 2.45, w: 2.78, h: 0.45, align: 'center', fontSize: 18, bold: true, color: C.background1, margin: 0, isTextBox: true, objectName: 'Label rata-rata' });
  s.addText('3,0', { x: 9.85, y: 3.0, w: 2.78, h: 1.3, align: 'center', valign: 'middle', fontFace: THEME.headFontFace, fontSize: 66, bold: true, color: C.background1, margin: 0, isTextBox: true, objectName: 'Nilai rata-rata' });
  s.addText('Rata-rata menyembunyikan ceritanya.', { x: M, y: 5.35, w: 11.9, h: 0.7, fontFace: THEME.headFontFace, fontSize: 28, italic: true, color: C.accent1, margin: 0, isTextBox: true, objectName: 'Kalimat kunci' });
  s.addNotes('0:50 — Ini konfliknya. Untuk Komunikasi klien, atasan memberi 2, rekan memberi 4, Budi memberi dirinya 3. Di spreadsheet, tiga angka ini dirata-rata menjadi 3,0. Terlihat biasa saja. Tidak ada yang bertanya kenapa atasan dan rekan melihat Budi begitu berbeda. Jeda di kalimat terakhir.');

  /* ═════════ 4 — Yang terjadi hari ini ═════════ */
  s = pres.addSlide({ masterName: 'Konten', sectionTitle: 'Cerita Budi' });
  s.addText('Lalu angka 3,0 itu diarsipkan', { placeholder: 'title' });
  const steps4 = [
    [ic.archive, 'Skor masuk arsip', 'Satu angka per indikator, disimpan untuk administrasi.'],
    [ic.eyeOff, 'Komentar tertulis tidak dibaca', 'Tidak ada yang sempat membaca 36 komentar tentang Budi.'],
    [ic.xCircle, 'Budi tidak mendapat rencana', 'Tidak ada yang tahu apa yang sebenarnya perlu diperbaiki.'],
    [ic.repeat, 'Semester depan terulang', 'Penilaian lagi, angka lagi, arsip lagi.'],
  ];
  steps4.forEach(([img, head, body], i) => {
    const y = 1.75 + i * 1.18;
    iconDot(s, img, M, y, 0.75, C.background2, 'Langkah ' + (i + 1));
    s.addText([
      { text: head, options: { fontSize: 19, bold: true, color: C.text1, breakLine: true } },
      { text: body, options: { fontSize: 15, color: C.accent4 } },
    ], { x: M + 1.0, y: y - 0.08, w: 5.9, h: 0.95, valign: 'top', margin: 0, isTextBox: true, objectName: 'Teks langkah ' + (i + 1) });
  });
  s.addShape(pres.ShapeType.roundRect, { x: 8.0, y: 1.75, w: 4.63, h: 4.55, rectRadius: 0.18, fill: { color: C.text2 }, line: { type: 'none' }, shadow: shadow(), objectName: 'Kartu angka' });
  s.addText('244', { x: 8.0, y: 2.05, w: 4.63, h: 1.5, align: 'center', valign: 'middle', fontFace: THEME.headFontFace, fontSize: 80, bold: true, color: C.background1, margin: 0, isTextBox: true, objectName: 'Angka 244' });
  s.addText('kutipan umpan balik untuk hanya 8 orang dalam 2 periode', { x: 8.35, y: 3.6, w: 3.93, h: 0.95, align: 'center', fontSize: 18, color: C.background1, margin: 0, isTextBox: true, objectName: 'Arti angka' });
  s.addText('Siapa yang sempat membacanya?', { x: 8.35, y: 4.7, w: 3.93, h: 0.75, align: 'center', fontFace: THEME.headFontFace, fontSize: 20, italic: true, bold: true, color: C.accent5, margin: 0, isTextBox: true, objectName: 'Pertanyaan' });
  s.addText('Data demo KerjaKitaAI', { x: 8.35, y: 5.7, w: 3.93, h: 0.3, align: 'center', fontSize: 11, color: C.accent5, margin: 0, isTextBox: true, objectName: 'Sumber angka' });
  s.addNotes('0:50 — Ini yang terjadi hari ini, bukan hanya pada Budi. Skor diarsipkan, komentar tertulis tidak dibaca, Budi tidak mendapat rencana, dan semester depan terulang. Di data demo kami saja ada 244 kutipan untuk 8 orang. Bayangkan perusahaan dengan ratusan karyawan. Tanyakan ke juri: siapa yang sempat membacanya?');

  /* ═════════ 5 — Titik balik ═════════ */
  pres.addSection({ title: 'Dengan KerjaKitaAI' });
  s = pres.addSlide({ masterName: 'Gelap', sectionTitle: 'Dengan KerjaKitaAI' });
  s.addText('Sebelum HR bertanya, Budi sudah ditandai', { placeholder: 'title' });
  s.addText([
    { text: 'Begitu hasil 360 diunggah, KerjaKitaAI membaca semuanya.', options: { breakLine: true } },
    { text: ' ', options: { fontSize: 10, breakLine: true } },
    { text: 'Ia menandai siapa yang perlu ditinjau, dan menjelaskan alasannya.', options: {} },
  ], { x: M, y: 2.1, w: 4.6, h: 2.6, fontSize: 22, color: C.background1, valign: 'top', margin: 0, isTextBox: true, objectName: 'Penjelasan' });
  // 1162x650 → rasio 1.788
  shot(s, 'budi-ditandai.png', 5.95, 1.95, 6.6, 6.6 / 1.788, 'Layar Budi ditandai');
  caption(s, 'Tangkapan layar asli aplikasi, data demo', 5.95, 5.95, 6.6, C.accent5);
  s.addNotes('0:50 — Titik balik. Sekarang dengan KerjaKitaAI: begitu data diunggah, sistem membaca semuanya dan menandai Budi, dengan alasannya, sebelum HR bertanya. Ini layar asli aplikasi kami. Kalimat kunci: GPT menunggu kamu bertanya; KerjaKitaAI bekerja sebelum kamu bertanya.');

  /* ═════════ 6 — Bukti ═════════ */
  s = pres.addSlide({ masterName: 'Konten', sectionTitle: 'Dengan KerjaKitaAI' });
  s.addText('Buktinya bercerita lain', { placeholder: 'title' });
  const cols6 = [
    ['Kata atasan', ['Janji check-in mingguan dengan klien terlewat dua kali.', 'Email klien dibalas dua hari kemudian tanpa penjelasan.', 'Follow-up penawaran tidak tercatat, klien menunggu tanpa kabar.']],
    ['Kata rekan kerja', ['Klien memuji respons yang cepat dan solutif.', 'Penjelasan ke klien mudah dipahami, tidak bertele-tele.', 'Penawaran dijelaskan dengan sabar sampai klien paham.']],
  ];
  cols6.forEach(([head, quotes], i) => {
    const x = M + i * 6.05;
    s.addShape(pres.ShapeType.roundRect, { x, y: 1.6, w: 5.85, h: 3.55, rectRadius: 0.15, fill: { color: C.background2 }, line: { type: 'none' }, objectName: 'Kartu ' + head });
    s.addText(head, { x: x + 0.35, y: 1.8, w: 5.2, h: 0.45, fontSize: 18, bold: true, color: C.accent1, margin: 0, isTextBox: true, objectName: 'Judul ' + head });
    s.addText(
      quotes.map((q, k) => ({ text: '“' + q + '”', options: { breakLine: k < quotes.length - 1, paraSpaceAfter: 10 } })),
      { x: x + 0.35, y: 2.35, w: 5.2, h: 2.65, fontSize: 17, italic: true, color: C.text1, valign: 'top', margin: 0, isTextBox: true, objectName: 'Kutipan ' + head }
    );
  });
  s.addText([
    { text: 'Polanya: ', options: { bold: true, color: C.accent1 } },
    { text: 'klien puas saat dilayani, tapi follow-up sering tidak tercatat. Itu yang perlu diklarifikasi, bukan langsung dinilai.', options: { color: C.text1 } },
  ], { x: M, y: 5.4, w: 11.9, h: 0.75, fontSize: 19, margin: 0, isTextBox: true, objectName: 'Pola' });
  caption(s, 'Kutipan asli dari data demo, ditemukan asisten KerjaKitaAI. Nama penilai disembunyikan; hanya perannya yang tampil.', M, 6.35, 11.9);
  s.addNotes('0:55 — HR bertanya ke asisten: bukti apa yang mendukung Komunikasi klien Budi? Asisten menemukan 20 kutipan, lengkap dengan peran penilai. Atasan melihat follow-up yang terlewat; rekan melihat klien yang puas. Dua-duanya benar. Masalahnya bukan kemampuan bicara Budi, tapi follow-up yang tidak tercatat. Angka 3,0 tidak pernah bisa menunjukkan ini.');

  /* ═════════ 7 — Keputusan ═════════ */
  s = pres.addSlide({ masterName: 'Konten', sectionTitle: 'Dengan KerjaKitaAI' });
  s.addText('Klarifikasi dulu, baru putuskan', { placeholder: 'title' });
  // 1300x692 → rasio 1.879
  shot(s, 'budi-klarifikasi.png', M + 0.12, 1.85, 6.2, 6.2 / 1.879, 'Layar klarifikasi Budi');
  caption(s, 'Layar profil Budi: perbedaan penilai ditinjau terpisah, tidak dirata-rata', M, 5.35, 6.4);
  const steps7 = [
    ['1', 'Klarifikasi perbedaan penilai', 'Atasan, rekan, dan Budi membahasnya dengan bukti di meja.'],
    ['2', 'Sepakati rencana pengembangan', 'Rencana menjawab penyebabnya, bukan skornya.'],
    ['3', 'Pantau di periode berikutnya', 'Data baru dibaca terhadap rencana itu: apakah gap-nya tertutup?'],
  ];
  steps7.forEach(([n, head, body], i) => {
    const y = 1.75 + i * 1.3;
    s.addShape(pres.ShapeType.ellipse, { x: 7.6, y, w: 0.7, h: 0.7, fill: { color: C.accent1 }, line: { type: 'none' }, objectName: 'Nomor ' + n });
    s.addText(n, { x: 7.6, y, w: 0.7, h: 0.7, align: 'center', valign: 'middle', fontSize: 20, bold: true, color: C.background1, margin: 0, isTextBox: true, objectName: 'Angka ' + n });
    s.addText([
      { text: head, options: { fontSize: 19, bold: true, color: C.text1, breakLine: true } },
      { text: body, options: { fontSize: 15, color: C.accent4 } },
    ], { x: 8.5, y: y - 0.05, w: 4.13, h: 1.15, valign: 'top', margin: 0, isTextBox: true, objectName: 'Teks keputusan ' + n });
  });
  s.addText('“Bahan diskusi pengembangan, bukan dasar promosi atau sanksi.”', { x: M, y: 5.95, w: 11.9, h: 0.5, fontFace: THEME.headFontFace, fontSize: 18, italic: true, color: C.accent1, margin: 0, isTextBox: true, objectName: 'Kalimat penjaga' });
  s.addNotes('0:50 — Di profil Budi, perbedaan penilai tidak dirata-rata; ditandai untuk diklarifikasi. HR mengklarifikasi dulu, lalu menyepakati rencana yang menjawab penyebabnya, dan periode berikutnya sistem membaca data baru terhadap rencana itu. Kalimat di bawah tertulis di aplikasi: ini bahan diskusi pengembangan, bukan dasar promosi atau sanksi. AI tidak memutuskan; HR yang memutuskan.');

  /* ═════════ 8 — Kenapa berhasil ═════════ */
  pres.addSection({ title: 'Kenapa berhasil' });
  s = pres.addSlide({ masterName: 'Konten', sectionTitle: 'Kenapa berhasil' });
  s.addText('AI biasa menunggu ditanya. KerjaKitaAI tidak', { placeholder: 'title' });
  const cards8 = [
    [ic.zap, 'Bekerja sebelum ditanya', 'Setiap data baru dibaca otomatis. HR langsung tahu siapa yang perlu ditinjau, dan kenapa.'],
    [ic.search, 'Setiap kesimpulan ada buktinya', 'Angka dihitung dengan rumus yang terlihat. Rangkuman selalu menunjuk ke kutipan aslinya.'],
    [ic.shield, 'Aman untuk orangnya', 'Penilai anonim, data tetap di sistem perusahaan, dan keputusan tetap di tangan HR.'],
  ];
  cards8.forEach(([img, head, body], i) => {
    const x = M + i * 4.05;
    s.addShape(pres.ShapeType.roundRect, { x, y: 1.85, w: 3.75, h: 4.2, rectRadius: 0.15, fill: { color: C.background1 }, line: { color: C.accent5, width: 1 }, shadow: shadow(), objectName: 'Kartu ' + head });
    iconDot(s, img, x + 0.4, 2.25, 0.95, C.accent1, head);
    s.addText(head, { x: x + 0.4, y: 3.45, w: 3.0, h: 0.95, fontSize: 21, bold: true, color: C.text1, valign: 'top', margin: 0, isTextBox: true, objectName: 'Judul ' + head });
    s.addText(body, { x: x + 0.4, y: 4.4, w: 3.0, h: 1.45, fontSize: 15, color: C.accent4, valign: 'top', margin: 0, isTextBox: true, objectName: 'Isi ' + head });
  });
  s.addNotes('0:45 — Modelnya AI umum; bedanya apa yang mengelilinginya. Satu: bekerja sebelum ditanya. Dua: setiap kesimpulan ada buktinya, jadi bisa dipakai untuk keputusan. Tiga: aman untuk orangnya, karena di produk HR kepercayaan adalah segalanya.');

  /* ═════════ 9 — Model bisnis ═════════ */
  pres.addSection({ title: 'Bisnis' });
  s = pres.addSlide({ masterName: 'Konten', sectionTitle: 'Bisnis' });
  s.addText('Model bisnis: SaaS', { placeholder: 'title' });
  const rows9 = [
    [ic.upload, 'Mulai dari file yang sudah ada', 'Perusahaan mengunggah Excel hasil 360 mereka. Tanpa integrasi, tanpa instalasi.'],
    [ic.refresh, 'Berlangganan', 'Satu aplikasi untuk banyak perusahaan; pembaruan sampai ke semua pelanggan sekaligus.'],
    [ic.briefcase, 'Untuk tim HR yang sudah menjalankan 360', 'Datanya sudah ada. Yang belum ada: waktu untuk membacanya.'],
  ];
  rows9.forEach(([img, head, body], i) => {
    const y = 1.85 + i * 1.35;
    iconDot(s, img, M, y, 0.8, C.accent1, 'Bisnis ' + (i + 1));
    s.addText([
      { text: head, options: { fontSize: 19, bold: true, color: C.text1, breakLine: true } },
      { text: body, options: { fontSize: 15, color: C.accent4 } },
    ], { x: M + 1.1, y: y - 0.08, w: 6.0, h: 1.15, valign: 'top', margin: 0, isTextBox: true, objectName: 'Teks bisnis ' + (i + 1) });
  });
  const flow = [['Excel hasil 360', C.background2, C.text1], ['KerjaKitaAI', C.accent1, C.background1], ['Keputusan pengembangan', C.background2, C.text1]];
  flow.forEach(([label, fill, ink], i) => {
    const y = 1.85 + i * 1.55;
    s.addShape(pres.ShapeType.roundRect, { x: 8.6, y, w: 4.03, h: 0.95, rectRadius: 0.12, fill: { color: fill }, line: { type: 'none' }, objectName: 'Alur ' + label });
    s.addText(label, { x: 8.6, y, w: 4.03, h: 0.95, align: 'center', valign: 'middle', fontSize: 19, bold: true, color: ink, margin: 0, isTextBox: true, objectName: 'Label alur ' + label });
    if (i < flow.length - 1) s.addImage({ data: ic.down, x: 10.37, y: y + 1.0, w: 0.5, h: 0.5, objectName: 'Panah alur ' + (i + 1) });
  });
  caption(s, 'Prototipe saat ini melayani satu perusahaan; multi-perusahaan ada di roadmap.', M, 6.35, 11.9);
  s.addNotes('0:45 — Model bisnis kami SaaS. Perusahaan mulai dari file yang sudah mereka punya, tanpa integrasi. Berlangganan, satu aplikasi untuk banyak perusahaan. Pembelinya tim HR yang sudah menjalankan 360: datanya sudah ada, yang belum ada adalah waktu untuk membacanya. Jangan sebut harga; bila ditanya, jawab lisan.');

  /* ═════════ 10 — Bukti eksekusi dan langkah berikutnya ═════════ */
  s = pres.addSlide({ masterName: 'Konten', sectionTitle: 'Bisnis' });
  s.addText('Sudah berjalan, siap diuji', { placeholder: 'title' });
  s.addShape(pres.ShapeType.roundRect, { x: M, y: 1.85, w: 4.6, h: 4.2, rectRadius: 0.18, fill: { color: C.background2 }, line: { type: 'none' }, objectName: 'Kartu eksekusi' });
  s.addText('4 hari', { x: M, y: 2.2, w: 4.6, h: 1.4, align: 'center', valign: 'middle', fontFace: THEME.headFontFace, fontSize: 72, bold: true, color: C.accent1, margin: 0, isTextBox: true, objectName: 'Angka 4 hari' });
  s.addText('untuk membangun aplikasi yang Anda lihat di cerita ini (repo dimulai 27 November 2026)', { x: M + 0.4, y: 3.7, w: 3.8, h: 1.1, align: 'center', fontSize: 16, color: C.text1, margin: 0, isTextBox: true, objectName: 'Arti 4 hari' });
  s.addText('225 tes otomatis lulus', { x: M + 0.4, y: 5.05, w: 3.8, h: 0.5, align: 'center', fontSize: 16, bold: true, color: C.accent4, margin: 0, isTextBox: true, objectName: 'Tes' });
  const tl = [
    ['Hari ini', 'Aplikasi berjalan dengan data demo'],
    ['Desember 2026', 'Demo Day'],
    ['Berikutnya', 'Pilot satu periode penilaian bersama problem owner'],
    ['Kemudian', 'Banyak perusahaan, satu aplikasi'],
  ];
  s.addShape(pres.ShapeType.line, { x: 6.55, y: 2.1, w: 0, h: 3.6, line: { color: C.accent5, width: 2 }, objectName: 'Garis waktu' });
  tl.forEach(([when, what], i) => {
    const y = 1.9 + i * 1.08;
    s.addShape(pres.ShapeType.ellipse, { x: 6.38, y: y + 0.12, w: 0.34, h: 0.34, fill: { color: i === 0 ? C.accent1 : C.background1 }, line: { color: C.accent1, width: 2 }, objectName: 'Titik ' + when });
    s.addText([
      { text: when, options: { fontSize: 14, bold: true, color: C.accent1, breakLine: true } },
      { text: what, options: { fontSize: 18, color: C.text1 } },
    ], { x: 7.0, y, w: 5.63, h: 0.95, valign: 'top', margin: 0, isTextBox: true, objectName: 'Tahap ' + when });
  });
  s.addNotes('0:45 — Ini bukan konsep. Aplikasi yang Anda lihat sudah berjalan, dibangun dalam 4 hari, dengan 225 tes otomatis. Berikutnya Demo Day, lalu pilot satu periode penilaian bersama problem owner, dengan metrik yang kami tetapkan bersama. Setelah itu: banyak perusahaan, satu aplikasi.');

  /* ═════════ 11 — Penutup ═════════ */
  pres.addSection({ title: 'Penutup' });
  s = pres.addSlide({ masterName: 'Gelap', sectionTitle: 'Penutup' });
  s.addText('Budi tidak butuh angka 3,0', { placeholder: 'title', align: 'left' });
  avatar(s, 9.6, 1.9, 2.9, C.accent1, C.background1, 120);
  s.addText('Ia butuh seseorang yang membaca ceritanya.', { x: M, y: 1.75, w: 8.2, h: 1.4, fontFace: THEME.headFontFace, fontSize: 32, italic: true, color: C.accent5, valign: 'top', margin: 0, isTextBox: true, objectName: 'Kalimat penutup' });
  s.addText([
    { text: 'GPT menunggu kamu bertanya.', options: { breakLine: true } },
    { text: 'KerjaKitaAI bekerja sebelum kamu bertanya.', options: { bold: true } },
  ], { x: M, y: 3.55, w: 8.2, h: 1.2, fontSize: 24, color: C.background1, valign: 'top', margin: 0, isTextBox: true, objectName: 'Kalimat pitch' });
  s.addText('Terima kasih · Tanya jawab', { x: M, y: 5.6, w: 8.2, h: 0.5, fontSize: 20, bold: true, color: C.accent5, margin: 0, isTextBox: true, objectName: 'Terima kasih' });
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
