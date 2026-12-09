import { useState } from 'react';
import type { CardView } from './cardCopy';

export function IncidentCard({ card }: { card: CardView }) {
  const [open, setOpen] = useState(false);

  return (
    <section className="fl-incident" aria-label="Incident card">
      {card.label ? <div className="fl-label fl-label-replay">{card.label}</div> : null}
      <h3 className={card.titleFailed ? 'fl-incident-title fl-failed' : 'fl-incident-title'}>
        {card.title}
      </h3>
      <p className="fl-incident-sentence">{card.sentence}</p>
      {card.openUrl ? (
        <a className="fl-incident-link" href={card.openUrl} target="_blank" rel="noreferrer">
          Open in Better Stack
        </a>
      ) : null}
      <button
        type="button"
        className="fl-details-toggle"
        aria-expanded={open}
        onClick={() => setOpen((v) => !v)}
      >
        Details <span aria-hidden>{open ? '−' : '+'}</span>
      </button>
      {open ? (
        <ul className="fl-details">
          {card.details.map((line, i) => (
            <li key={`${i}-${line}`}>{line}</li>
          ))}
        </ul>
      ) : null}
    </section>
  );
}
