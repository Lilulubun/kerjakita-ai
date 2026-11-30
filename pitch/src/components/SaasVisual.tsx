import Reveal from '../deck/Reveal';

/* SaaS diagram: several companies → one KerjaKitaAI → each company's HR
   dashboard. Plain React + CSS + SVG, tokens only, wraps on narrow screens. */

const chip: React.CSSProperties = {
  padding: '10px 16px',
  borderRadius: 'var(--radius-sm)',
  border: '1px solid var(--hair)',
  background: 'var(--surface)',
  color: 'var(--fg)',
  fontWeight: 600,
  fontSize: 'clamp(13px, 1.3vw, 16px)',
  textAlign: 'center',
  flex: '1 1 110px',
  minWidth: 0,
};

const tag: React.CSSProperties = {
  display: 'block',
  marginTop: 2,
  color: 'var(--fg-muted)',
  fontWeight: 500,
  fontSize: '0.78em',
};

function Arrow() {
  return (
    <svg
      width="22"
      height="34"
      viewBox="0 0 22 34"
      fill="none"
      stroke="var(--primary)"
      strokeWidth="2.2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden
      style={{ display: 'block', margin: '0 auto' }}
    >
      <path d="M11 3v26M4 22l7 8 7-8" />
    </svg>
  );
}

export default function SaasVisual() {
  return (
    <div
      style={{
        width: '100%',
        padding: 'clamp(20px, 4vw, 52px)',
        display: 'flex',
        flexDirection: 'column',
        gap: 10,
        maxWidth: 560,
      }}
    >
      <Reveal delay={0.1}>
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          {['Perusahaan A', 'Perusahaan B', 'Perusahaan C'].map((n) => (
            <div key={n} style={chip}>
              {n}
              <span style={tag}>Excel · MCP</span>
            </div>
          ))}
        </div>
      </Reveal>
      <Reveal delay={0.25}>
        <Arrow />
      </Reveal>
      <Reveal delay={0.4}>
        <div
          style={{
            padding: 'clamp(16px, 2.2vw, 26px)',
            borderRadius: 'var(--radius)',
            background: 'var(--accent)',
            color: 'var(--accent-ink)',
            textAlign: 'center',
            boxShadow: 'var(--glow)',
          }}
        >
          <div
            style={{
              fontWeight: 800,
              fontSize: 'clamp(20px, 2.4vw, 30px)',
              letterSpacing: '-0.01em',
            }}
          >
            KerjaKitaAI
          </div>
          <div style={{ opacity: 0.9, fontSize: 'clamp(12px, 1.2vw, 15px)' }}>
            Satu aplikasi · berlangganan · tanpa instalasi
          </div>
        </div>
      </Reveal>
      <Reveal delay={0.55}>
        <Arrow />
      </Reveal>
      <Reveal delay={0.7}>
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          {['Dashboard HR A', 'Dashboard HR B', 'Dashboard HR C'].map((n) => (
            <div
              key={n}
              style={{
                ...chip,
                background: 'var(--surface-2)',
                color: 'var(--primary)',
              }}
            >
              {n}
            </div>
          ))}
        </div>
      </Reveal>
    </div>
  );
}
