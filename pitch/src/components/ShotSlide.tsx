import type { ReactNode } from 'react';
import Reveal from '../deck/Reveal';
import BrowserFrame from './BrowserFrame';

/* Text column + a wide real-app screenshot in a browser frame. Unlike Split
   (50/50) the frame gets two thirds of the slide so app text stays legible.
   `flip` puts the frame on the left. Stacks on narrow screens. Tokens only. */
export default function ShotSlide({
  kicker,
  title,
  body,
  src,
  alt,
  flip,
}: {
  kicker?: string;
  title: ReactNode;
  body?: ReactNode;
  src: string;
  alt: string;
  flip?: boolean;
  nav?: string;
  notes?: string;
}) {
  return (
    <div className="slide full">
      <style>{`
        .shotslide{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,2.1fr);
          gap:clamp(24px,3.6vw,60px);align-items:center;width:100%;height:100%;
          padding:var(--gutter-y) var(--gutter)}
        .shotslide.flip{grid-template-columns:minmax(0,2.1fr) minmax(0,1fr)}
        .shotslide.flip .shot-text{order:2}
        .shot-frame img{display:block;width:100%;height:auto}
        @media (max-width:860px){
          .shotslide,.shotslide.flip{grid-template-columns:minmax(0,1fr);align-content:center;
            gap:22px;padding:56px 20px 110px}
          .shotslide.flip .shot-text{order:0}
        }
      `}</style>
      <div className={'shotslide' + (flip ? ' flip' : '')}>
        <div className="shot-text">
          {kicker && (
            <Reveal>
              <div className="kicker">{kicker}</div>
            </Reveal>
          )}
          <Reveal delay={0.08}>
            <h2
              className="headline"
              style={{ fontSize: 'clamp(28px,3.4vw,46px)' }}
            >
              {title}
            </h2>
          </Reveal>
          {body && (
            <Reveal delay={0.16}>
              <div className="lead">{body}</div>
            </Reveal>
          )}
        </div>
        <Reveal delay={0.2} className="shot-frame">
          <BrowserFrame url="KerjaKitaAI · data demo">
            <img src={src} alt={alt} />
          </BrowserFrame>
        </Reveal>
      </div>
    </div>
  );
}
