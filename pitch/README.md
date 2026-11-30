# Deck pitch KerjaKitaAI

Deck presentasi untuk ANGEL Innovation Hackathon 2026 (1 Desember 2026), dibangun dengan
[Bolt Slides](https://github.com/stackblitz/bolt-slides) (MIT, lihat `LICENSE`).
Rencana dan sumber setiap angka: [`../docs/PLAN-PITCH-DECK.md`](../docs/PLAN-PITCH-DECK.md).

```bash
cd pitch
npm install
npm run dev        # presentasi di http://localhost:5173
npm run build      # hasil statis di dist/ (bisa dibuka dari path mana pun)
```

- 15 slide utama (±10 menit) + 4 slide lampiran untuk tanya jawab. Catatan bicara ada di mode presenter (`P`).
- Tema (emerald) hanya di blok `:root` pada `src/styles/tokens.css`. Engine di `src/deck/` tidak diubah.
- Layar aplikasi di `public/crop-*.png` adalah tangkapan asli aplikasi dengan data demo.
