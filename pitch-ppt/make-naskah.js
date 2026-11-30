/* Menulis docs/NASKAH-PITCH.md dari naskah.js (satu sumber dengan catatan pembicara). */
const fs = require('fs');
const path = require('path');
const naskah = require('./naskah');

const lines = [
  '# Naskah pitch KerjaKitaAI',
  '',
  'ANGEL Innovation Hackathon 2026 · 1 Desember 2026 · ±9 menit presentasi + ±6 menit tanya jawab.',
  'Deck: `pitch-ppt/KerjaKitaAI-Pitch-ANGEL-2026.pptx` (naskah yang sama ada di catatan pembicara).',
  '"(jeda)" berarti berhenti sejenak. Budi adalah tokoh fiktif dari data demo; semua angka dan kutipan berasal dari data itu.',
  '',
];
naskah.forEach((n, i) => {
  lines.push(`## Slide ${i + 1} · ${n.judul} (${n.waktu})`, '', n.teks, '');
});
lines.push('## Persiapan tanya jawab', '');
naskah.tanyaJawab.forEach(([q, a]) => lines.push(`**${q}**`, a, ''));

const out = path.join(__dirname, '..', 'docs', 'NASKAH-PITCH.md');
fs.writeFileSync(out, lines.join('\n'));
console.log('wrote', out);
