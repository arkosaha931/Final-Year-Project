import { useMemo } from "react";

const SIZE = 25;

// A decorative, deterministic QR-like grid with real finder patterns.
function useOrnamentGrid() {
  return useMemo(() => {
    const cells = [];
    const inFinder = (r, c) => {
      const corners = [[0, 0], [0, SIZE - 7], [SIZE - 7, 0]];
      for (const [fr, fc] of corners) {
        if (r >= fr && r < fr + 7 && c >= fc && c < fc + 7) {
          const lr = r - fr, lc = c - fc;
          const ring = lr === 0 || lr === 6 || lc === 0 || lc === 6;
          const core = lr >= 2 && lr <= 4 && lc >= 2 && lc <= 4;
          return { finder: true, on: ring || core };
        }
        // quiet separator around finder
        if (r >= fr - 1 && r <= fr + 7 && c >= fc - 1 && c <= fc + 7) return { finder: true, on: false };
      }
      return null;
    };
    for (let r = 0; r < SIZE; r++) {
      for (let c = 0; c < SIZE; c++) {
        const f = inFinder(r, c);
        const seed = Math.sin(r * 91.7 + c * 37.3) * 10000;
        const on = f ? f.on : seed - Math.floor(seed) > 0.52;
        cells.push({ on, finder: !!f, delay: ((r + c) % 12) * 0.25 });
      }
    }
    return cells;
  }, []);
}

const PILLARS = [
  {
    no: "I",
    title: "Feature analysis",
    body: "Module density, alignment irregularities, texture and payload descriptors, classified by Random Forest, SVM and Logistic Regression.",
  },
  {
    no: "II",
    title: "Image analysis",
    body: "Raw QR images passed straight to convolutional networks (a custom baseline, VGG and ResNet) that learn the patterns themselves.",
  },
  {
    no: "III",
    title: "Explanation",
    body: "Every verdict comes with its reasoning: feature importance for the classical models and Grad-CAM heatmaps for the networks.",
  },
];

export default function Home({ onAnalyse }) {
  const cells = useOrnamentGrid();

  return (
    <>
      <section className="hero">
        <div className="hero-copy">
          <p className="eyebrow">Malicious QR-code detection</p>
          <h1 className="display">
            Every code <em>tells a story.</em>
            <br />
            Read it before you scan.
          </h1>
          <p className="lede">
            Two complementary lenses — handcrafted features and deep vision — examine a QR
            code and tell you whether it is safe, what it contains, and why.
          </p>
          <div className="hero-actions">
            <button className="btn btn-gold" onClick={onAnalyse}>
              Analyse a QR code <span className="arrow">→</span>
            </button>
            <a className="link-quiet" href="#method">How it works</a>
          </div>
        </div>

        <div className="ornament" aria-hidden="true">
          <div className="ornament-frame">
            <div className="ornament-grid" style={{ gridTemplateColumns: `repeat(${SIZE}, 1fr)` }}>
              {cells.map((cell, i) => (
                <span
                  key={i}
                  className={`mod ${cell.on ? "on" : ""} ${cell.finder ? "finder" : ""}`}
                  style={{ animationDelay: `${cell.delay}s` }}
                />
              ))}
            </div>
            <div className="ornament-beam" />
          </div>
          <span className="corner tl" /><span className="corner tr" />
          <span className="corner bl" /><span className="corner br" />
        </div>
      </section>

      <section className="rule-strip">
        <div><span className="stat">2</span><span className="stat-label">detection paradigms</span></div>
        <div><span className="stat">6+</span><span className="stat-label">models compared</span></div>
        <div><span className="stat">URL · UPI · Wi-Fi</span><span className="stat-label">payloads decoded</span></div>
        <div><span className="stat">Grad-CAM</span><span className="stat-label">visual explanations</span></div>
      </section>

      <section className="method" id="method">
        <div className="section-head">
          <p className="eyebrow">Method</p>
          <h2 className="display-sm">Two lenses, one verdict.</h2>
        </div>
        <div className="pillars">
          {PILLARS.map((p) => (
            <article className="pillar" key={p.no}>
              <span className="pillar-no">{p.no}</span>
              <h3>{p.title}</h3>
              <p>{p.body}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="about" id="about">
        <blockquote>
          “Users can't read a QR code's contents just by looking at it. This system checks
          the code before anyone has to trust it.”
        </blockquote>
        <p className="muted small">
          Final-year project · B.Tech CSE (Cyber Security) · Techno Main Salt Lake
        </p>
        <button className="btn btn-ghost" onClick={onAnalyse}>Begin an analysis</button>
      </section>
    </>
  );
}
