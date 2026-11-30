import type { CSSProperties, ReactNode } from 'react';
import Deck from './deck/Deck';
import Slide from './deck/Slide';
import Build from './deck/Build';
import Reveal from './deck/Reveal';
import Cover from './components/Cover';
import BigNumber from './components/BigNumber';
import Contrast from './components/Contrast';
import Steps from './components/Steps';
import Split from './components/Split';
import Chat from './components/Chat';
import Bento from './components/Bento';
import Comparison from './components/Comparison';
import Tabs from './components/Tabs';
import StatGrid from './components/StatGrid';
import Timeline from './components/Timeline';
import Table from './components/Table';
import CountUp from './components/CountUp';
import ShotSlide from './components/ShotSlide';
import SaasVisual from './components/SaasVisual';

/* ══════════════════════════════════════════════════════════════════════
   KerjaKitaAI — pitch ANGEL Innovation Hackathon 2026 (1 Desember 2026).
   15 slide (±10 menit) + lampiran untuk tanya jawab. Rencana: docs/PLAN-PITCH-DECK.md.
   Semua angka berasal dari repo/PRD. Layar adalah tangkapan asli aplikasi dengan data demo.
   ══════════════════════════════════════════════════════════════════════ */

const asset = (f: string) => import.meta.env.BASE_URL + f;

const center: CSSProperties = { textAlign: 'center', marginInline: 'auto' };

function Head({ kicker, children }: { kicker: string; children: ReactNode }) {
  return (
    <Reveal>
      <div className="kicker" style={{ ...center, marginBottom: 12 }}>
        {kicker}
      </div>
      <h2
        className="headline"
        style={{ ...center, marginBottom: 'clamp(20px,3.5vh,34px)' }}
      >
        {children}
      </h2>
    </Reveal>
  );
}

const accent = (t: string) => <span className="accent-text">{t}</span>;

export default function App() {
  return (
    <Deck>
      {/* 1 — Sampul (0:20) */}
      <Cover
        nav="Sampul"
        notes="0:20 — Sapa juri. Satu kalimat: KerjaKitaAI membuat hasil penilaian kinerja benar-benar dibaca dan dipakai. Jangan jelaskan apa pun dulu."
        kicker="ANGEL Innovation Hackathon 2026 · Track AI"
        title={<span className="accent-text">KerjaKitaAI</span>}
        subtitle="Penilaian kinerja yang dibaca, lalu dipakai."
        foot="1 Desember 2026"
      />

      {/* 2 — Masalah (0:45) */}
      <Slide
        center
        nav="Masalah"
        notes="0:45 — Tiga klik, tiga beban. (1) Penilai mengandalkan ingatan terakhir. (2) Feedback tertulis dibaca manual atau tidak sama sekali. (3) Hasil berhenti sebagai arsip. Jeda sebentar sebelum klik ketiga."
      >
        <Reveal>
          <h2
            className="headline"
            style={{ ...center, marginBottom: 'clamp(18px,3.5vh,34px)' }}
          >
            Penilaian ada. {accent('Tapi tidak dibaca.')}
          </h2>
        </Reveal>
        <Build at={1}>
          <p className="lead" style={{ ...center, maxWidth: 760 }}>
            Penilai menilai dari ingatan terakhir, bukan dari seluruh periode.
          </p>
        </Build>
        <Build at={2}>
          <p className="lead" style={{ ...center, maxWidth: 760 }}>
            Feedback tertulis dibaca manual, atau tidak dibaca sama sekali.
          </p>
        </Build>
        <Build at={3}>
          <p className="lead" style={{ ...center, maxWidth: 760 }}>
            Hasilnya berhenti sebagai arsip, bukan keputusan training atau karier.
          </p>
        </Build>
      </Slide>

      {/* 3 — Satu angka (0:30) */}
      <BigNumber
        nav="Satu angka"
        notes="0:30 — Ini data demo kami, bukan klaim pasar. 244 kutipan feedback untuk hanya 8 orang di 2 periode. Bayangkan ratusan karyawan. Tanyakan: siapa yang sempat membaca semuanya?"
        kicker="Data demo kami"
        value={<CountUp to={244} />}
        caption="kutipan umpan balik untuk hanya 8 orang di 2 periode. Siapa yang sempat membacanya?"
        foot="Data demo KerjaKitaAI: 8 karyawan fiktif, 2 periode penilaian"
      />

      {/* 4 — Sekarang vs dengan KerjaKitaAI (0:40) */}
      <Contrast
        nav="Sebelum dan sesudah"
        notes="0:40 — Biarkan panel kiri terasa dulu, baru bicara ke kanan. Poin kunci: bukan mengganti 360. 360 tetap berjalan seperti biasa; kami bekerja setelah datanya terkumpul."
        kicker="Yang berubah"
        title="Dari arsip menjadi keputusan."
        left={{
          label: 'Sekarang',
          title: 'Data ada, tidak terbaca',
          points: [
            'Feedback tertulis dibaca manual, atau tidak sama sekali',
            'Penilaian bertumpu pada kesan dan ingatan terakhir',
            'Hasil berhenti sebagai skor dan arsip',
          ],
        }}
        right={{
          label: 'Dengan KerjaKitaAI',
          title: 'Terbaca, terlacak, terpakai',
          points: [
            'Seluruh data satu periode terbaca sekaligus',
            'Setiap kesimpulan bisa ditelusuri ke buktinya',
            'Hasil menjadi rencana pengembangan yang dipantau',
          ],
        }}
      />

      {/* 5 — Cara kerja (0:45) */}
      <Steps
        nav="Cara kerja"
        notes="0:45 — Empat langkah. Tekankan langkah 2: AI tidak pernah menulis langsung ke data; semua lewat staging dan persetujuan HR. 360 sendiri tetap konvensional di luar aplikasi."
        kicker="Cara kerja"
        title="Dari Excel ke keputusan."
        items={[
          { title: 'Unggah', body: 'File Excel hasil 360, atau lewat MCP dari HRIS.' },
          {
            title: 'HR menyetujui',
            body: 'Data masuk staging dulu. Tidak ada yang masuk tanpa persetujuan.',
          },
          {
            title: 'AI membaca',
            body: 'Profil per indikator, tema, dan bukti dari feedback tertulis.',
          },
          {
            title: 'Keputusan',
            body: 'Rencana pengembangan, pemantauan, dan catatan keputusan.',
          },
        ]}
      />

      {/* 6 — Beranda (0:45) */}
      <ShotSlide
        nav="Beranda"
        notes="0:45 — Ini aplikasi asli dengan data demo. Setelah impor, sistem sendiri menandai siapa yang perlu ditinjau dan alasannya: contoh Ana, Ketelitian dokumen di bawah standar pada 2 periode berturut-turut. HR tidak perlu bertanya dulu."
        kicker="Beranda"
        title={
          <>
            Bekerja {accent('sebelum')} ditanya.
          </>
        }
        body="Setelah data masuk, sistem menandai siapa yang perlu ditinjau dan alasannya, tanpa menunggu HR bertanya."
        src={asset('crop-beranda.png')}
        alt="Beranda KerjaKitaAI: karyawan perlu ditinjau dan pola umpan balik tim"
      />

      {/* 7 — Profil (0:45) */}
      <ShotSlide
        flip
        nav="Profil"
        notes="0:45 — Setiap angka punya asal-usul: nilai aktual vs standar per indikator, dengan sumber dan rumusnya. Perhatikan kalimat di atas kartu: bahan diskusi pengembangan, bukan dasar promosi atau sanksi. Itu disengaja."
        kicker="Profil kinerja"
        title={
          <>
            Setiap angka {accent('punya asal-usul.')}
          </>
        }
        body="Nilai aktual dibandingkan standar tiap indikator. Angka dihitung, bukan ditebak AI, dan bisa ditelusuri ke sumbernya."
        src={asset('crop-profil.png')}
        alt="Profil kinerja Ana: nilai aktual dan standar per indikator"
      />

      {/* 8 — Asisten (0:50) */}
      <Chat
        nav="Asisten"
        notes="0:50 — Jawaban asli dari aplikasi (diringkas). Perhatikan: asisten jujur. Tidak ada indikator Budi yang memenuhi standar, dan untuk Komunikasi klien ia menunjukkan penilai berbeda pendapat, bukan menyembunyikannya. Lalu bukti: kutipan lengkap dengan peran penilai, tanpa nama."
        kicker="Asisten"
        title="Tanya datanya. Dapat buktinya."
        name="Asisten KerjaKitaAI"
        messages={[
          { from: 'user', text: 'Budi bagus di aspek apa?' },
          {
            from: 'ai',
            text: 'Semester 2 2026: belum ada indikator Budi yang memenuhi standar. Tiga di bawah standar (Ketelitian dokumen, Pengelolaan peluang, Kolaborasi lintas tim: nilai 3,0 dari standar 4,0). Komunikasi klien perlu klarifikasi: atasan 2,0, rekan 4,0, diri sendiri 3,0.',
          },
          { from: 'user', text: 'Bukti apa yang mendukung Komunikasi klien Budi?' },
          {
            from: 'ai',
            text: 'Ada 20 kutipan, lengkap dengan peran penilai. Rekan: “Klien memuji respons yang cepat dan solutif.” Atasan: “Janji check-in mingguan dengan klien terlewat dua kali.”',
          },
        ]}
      />

      {/* 9 — Kepercayaan (0:50) */}
      <Bento
        nav="Kepercayaan"
        notes="0:50 — Di produk HR, kepercayaan adalah fitur utama. Mulai dari anonimitas (hanya peran), lalu 'bukan alat sanksi'. Tiga tile bawah: angka dihitung deterministik, AI tidak menulis langsung, data tetap di sistem perusahaan."
        kicker="Kepercayaan"
        title="Dirancang agar HR berani memakainya."
        tiles={[
          {
            k: 'Anonim',
            title: 'Hanya peran penilai',
            body: 'Identitas penilai disembunyikan di semua tampilan, termasuk lewat MCP.',
            c: 6,
            variant: 'glow',
          },
          {
            k: 'Bukan alat sanksi',
            title: 'Bahan diskusi pengembangan',
            body: 'Bukan dasar promosi atau sanksi. Tidak ada keputusan otomatis.',
            c: 6,
          },
          {
            k: 'Angka',
            title: 'Dihitung, bukan ditebak',
            body: 'Rating dan rata-rata dihitung pasti, lengkap dengan sumber dan rumus.',
            c: 4,
          },
          {
            k: 'Persetujuan HR',
            title: 'AI tidak menulis langsung',
            body: 'Impor masuk staging dan menunggu persetujuan HR.',
            c: 4,
          },
          {
            k: 'Data',
            title: 'Tetap di sistem perusahaan',
            body: 'Tidak ditempel ke chatbot publik.',
            c: 4,
            variant: 'accent',
          },
        ]}
      />

      {/* 10 — Perbandingan (0:40) */}
      <Slide
        nav="Perbandingan"
        notes="0:40 — Bedanya bukan modelnya; modelnya umum. Bedanya apa yang mengelilinginya: ingatan terstruktur, proses, jejak audit, agen yang bekerja sebelum ditanya. 'GPT menunggu kamu bertanya.' Dashboard memori hanya menunjukkan apa yang tersimpan, bukan apa yang harus diputuskan."
      >
        <Head kicker="Dibanding alternatif">Bedanya ada di sekeliling modelnya.</Head>
        <Reveal>
          <div style={{ maxWidth: 860, marginInline: 'auto' }}>
            <Comparison
              cols={['', 'KerjaKitaAI', 'Spreadsheet', 'Chatbot AI umum']}
              highlight={0}
              rows={[
                { label: 'Membaca feedback tertulis', values: [true, false, 'Bila ditempel'] },
                { label: 'Konteks dan aturan penilaian', values: [true, false, false] },
                { label: 'Jejak audit ke bukti', values: [true, false, false] },
                { label: 'Bekerja sebelum ditanya', values: [true, false, false] },
                { label: 'Data tetap di sistem perusahaan', values: [true, true, false] },
              ]}
            />
          </div>
        </Reveal>
      </Slide>

      {/* 11 — Data masuk (0:40) */}
      <Slide
        center
        nav="Data masuk"
        notes="0:40 — Klik tiap tab. Excel dan MCP sudah jalan; connector HRIS masih rencana dan pilihan layernya (Composio atau OpenConnector) belum diputuskan. Jangan klaim integrasi yang belum ada. Untuk HRIS custom seperti milik PT Javan: lewat MCP dan copy prompt."
      >
        <Head kicker="Data masuk">Lewat pintu yang sudah ada.</Head>
        <Reveal style={{ maxWidth: 780, marginInline: 'auto', width: '100%' }}>
          <Tabs
            tabs={[
              {
                label: 'Excel',
                content: (
                  <p className="lead" style={{ margin: 0 }}>
                    Klien tanpa HRIS cukup unggah file Excel. Kolom, standar, dan skala dibaca dari file mereka sendiri, dengan pratinjau sebelum disetujui.{' '}
                    <strong className="accent-text">Sudah jalan.</strong>
                  </p>
                ),
              },
              {
                label: 'MCP',
                content: (
                  <p className="lead" style={{ margin: 0 }}>
                    Aplikasi HRIS custom menyambungkan datanya lewat 13 tool MCP (10 baca, 3 tulis ke staging), dipandu copy prompt.{' '}
                    <strong className="accent-text">Sudah jalan.</strong>
                  </p>
                ),
              },
              {
                label: 'Connector HRIS',
                content: (
                  <p className="lead" style={{ margin: 0 }}>
                    Untuk HRIS yang ada di katalog connector. Pilihan layer belum diputuskan.{' '}
                    <strong style={{ color: 'var(--fg-muted)' }}>Rencana.</strong>
                  </p>
                ),
              },
            ]}
          />
        </Reveal>
      </Slide>

      {/* 12 — SaaS (0:45) */}
      <Split
        nav="Model bisnis"
        notes="0:45 — Model bisnis: SaaS. Berlangganan, tanpa instalasi, satu aplikasi untuk banyak perusahaan, pembaruan sampai ke semua sekaligus. Jujur: prototipe saat ini melayani satu perusahaan; multi-perusahaan ada di roadmap. Harga belum ditetapkan, jangan sebut angka. Bila ditanya harga: jawab lisan, siapkan jawabannya."
        kicker="Model bisnis"
        title={
          <>
            Model bisnis: {accent('SaaS.')}
          </>
        }
        body={
          <>
            Berlangganan, tanpa instalasi. Satu aplikasi untuk banyak perusahaan, pembaruan sampai ke semua pelanggan sekaligus. Data masuk lewat Excel atau MCP, tanpa integrasi khusus per klien.
            <span
              style={{
                display: 'block',
                marginTop: 14,
                fontSize: '0.78em',
                color: 'var(--fg-muted)',
              }}
            >
              Prototipe saat ini melayani satu perusahaan; multi-perusahaan ada di roadmap.
            </span>
          </>
        }
        media={<SaasVisual />}
      />

      {/* 13 — Eksekusi (0:40) */}
      <StatGrid
        nav="Eksekusi"
        notes="0:40 — Bukti eksekusi, bukan traksi pelanggan. Repo mulai 27 November; dalam 4 hari: 140+ commit, 225 tes otomatis lulus, berjalan di satu VPS dengan memori ±250–350 MB. Angka tes dari make check, 30 November."
        kicker="Eksekusi"
        title="Dibangun dalam 4 hari."
        stats={[
          {
            value: <CountUp to={140} suffix="+" />,
            label: 'commit',
            caption: 'sejak 27 November 2026',
          },
          {
            value: <CountUp to={225} />,
            label: 'tes otomatis lulus',
            caption: 'lint bersih',
          },
          {
            value: <CountUp to={13} />,
            label: 'tool MCP',
            caption: '10 baca, 3 tulis ke staging',
          },
          {
            value: <CountUp to={1} />,
            label: 'VPS',
            caption: '±250–350 MB RAM',
          },
        ]}
      />

      {/* 14 — Roadmap (0:40) */}
      <Slide
        nav="Roadmap"
        notes="0:40 — Jangan beri tanggal yang belum diputuskan. Yang pasti: 1 Desember pitching, Demo Day Desember 2026. Pilot dengan problem owner, metrik ditetapkan bersama."
      >
        <Head kicker="Arah">Dari prototipe ke produk.</Head>
        <div style={{ maxWidth: 580, marginInline: 'auto' }}>
          <Timeline
            items={[
              { time: '1 Des 2026', title: 'Pitching', body: 'Aplikasi hidup dengan data demo.' },
              { time: 'Des 2026', title: 'Demo Day', body: 'Demo penuh: asisten, MCP, rencana pengembangan.' },
              { time: 'Berikutnya', title: 'Pilot', body: 'Satu periode penilaian bersama problem owner; metrik ditetapkan bersama.' },
              { time: 'Kemudian', title: 'Connector HRIS dan multi-perusahaan', body: 'SaaS penuh.' },
            ]}
          />
        </div>
      </Slide>

      {/* 15 — Penutup (0:30) */}
      <Slide
        center
        nav="Penutup"
        notes="0:30 — Ulangi kalimat pitch, lalu buka tanya jawab (±5 menit). Jawaban siap pakai: lihat docs/PLAN-PITCH-DECK.md §6. Lampiran (arsitektur, 13 tool MCP, laporan organisasi, unggah) ada setelah slide ini."
      >
        <Reveal>
          <div className="kicker" style={{ ...center, marginBottom: 14 }}>
            Terima kasih
          </div>
          <h2 className="headline" style={{ ...center, maxWidth: 980 }}>
            GPT menunggu kamu bertanya. {accent('KerjaKitaAI bekerja sebelum kamu bertanya.')}
          </h2>
        </Reveal>
        <Build at={1}>
          <p className="lead" style={{ ...center }}>
            Tanya jawab.
          </p>
        </Build>
      </Slide>

      {/* ───────────── Lampiran untuk tanya jawab ───────────── */}

      {/* L1 — Arsitektur */}
      <Slide
        nav="Lampiran · Arsitektur"
        notes="Lampiran — tunjukkan hanya bila ditanya soal teknologi. Satu monolit, satu repo, satu proses; graph dimodelkan sebagai tabel Postgres karena Neo4j tidak muat di VPS (minimum resmi 2 GB)."
      >
        <Head kicker="Lampiran">Arsitektur.</Head>
        <Reveal>
          <Table
            columns={['Lapisan', { label: 'Pilihan', align: 'left' }]}
            rows={[
              ['Backend', 'Python 3.12 + FastAPI, satu monolit'],
              ['Database dan graph', 'PostgreSQL 16; graph sebagai tabel (adjacency list + JSONB + CTE rekursif)'],
              ['Frontend', 'Jinja2 + HTMX, di-render server'],
              ['MCP', 'FastMCP di /mcp/v1 (Streamable HTTP)'],
              ['AI', 'Model lewat router yang kompatibel dengan OpenAI'],
              ['Deploy', 'Dokploy Compose, 2 service (app + db)'],
            ]}
            caption="Sumber: PRD v2, riset tech stack 27 November 2026"
          />
        </Reveal>
      </Slide>

      {/* L2 — MCP */}
      <Slide
        nav="Lampiran · MCP"
        notes="Lampiran — 13 tool: 10 baca, 3 tulis ke staging. Tidak ada tool update/delete, dan tidak ada tool yang menjalankan 360, menilai, atau merekomendasikan. Satu token Bearer per customer."
      >
        <Head kicker="Lampiran">13 tool MCP.</Head>
        <Reveal>
          <Table
            columns={['Jenis', { label: 'Tool', align: 'left' }]}
            rows={[
              [
                'Baca (10)',
                'describe_schema · list_imports · list_people · get_person · search_evidence · get_evidence · list_themes · list_alerts · list_development_plans · get_progress',
              ],
              [
                'Tulis ke staging (3)',
                'submit_360_results · submit_evidence · propose_decision',
              ],
            ]}
            caption="Impor menunggu persetujuan HR. Identitas penilai disembunyikan (hanya peran). Satu token Bearer per customer."
          />
        </Reveal>
      </Slide>

      {/* L3 — Laporan organisasi */}
      <ShotSlide
        flip
        nav="Lampiran · Laporan"
        notes="Lampiran — laporan organisasi: nilai rata-rata tiap kompetensi per periode (radar), karyawan yang perlu ditinjau. Data demo."
        kicker="Lampiran"
        title={
          <>
            Laporan {accent('organisasi.')}
          </>
        }
        body="Nilai rata-rata tiap kompetensi per periode, dan berapa karyawan yang perlu ditinjau."
        src={asset('crop-laporan.png')}
        alt="Laporan organisasi: radar nilai rata-rata tiap kompetensi"
      />

      {/* L4 — Unggah */}
      <ShotSlide
        nav="Lampiran · Unggah"
        notes="Lampiran — unggah hasil penilaian: empat langkah (unggah file, cek kolom, tinjau data, selesai). Data belum langsung masuk; HR memeriksa kolom, skala, standar, dan data bermasalah dulu."
        kicker="Lampiran"
        title={
          <>
            Unggah {accent('hasil penilaian.')}
          </>
        }
        body="Empat langkah: unggah file, cek kolom, tinjau data, selesai. Data tidak langsung masuk sebelum HR menyetujui."
        src={asset('crop-unggah.png')}
        alt="Unggah hasil penilaian kinerja"
      />
    </Deck>
  );
}
