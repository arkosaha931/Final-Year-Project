import { useState } from "react";
import Home from "./components/Home.jsx";
import AnalyzeModal from "./components/AnalyzeModal.jsx";
import Result from "./components/Result.jsx";

export default function App() {
  const [view, setView] = useState("home"); // "home" | "result"
  const [modalOpen, setModalOpen] = useState(false);
  const [analysis, setAnalysis] = useState(null); // { result, imageUrl, fileName }

  const openModal = () => setModalOpen(true);

  const handleComplete = (payload) => {
    if (analysis?.imageUrl) URL.revokeObjectURL(analysis.imageUrl);
    setAnalysis(payload);
    setModalOpen(false);
    setView("result");
    window.scrollTo({ top: 0, behavior: "instant" });
  };

  const goHome = () => {
    setView("home");
    window.scrollTo({ top: 0, behavior: "instant" });
  };

  return (
    <div className="app">
      <div className="grain" aria-hidden="true" />

      <header className="nav">
        <button className="brand" onClick={goHome}>
          <span className="brand-mark">◆</span>
          <span className="brand-name">QR&nbsp;SENTINEL</span>
        </button>
        <nav className="nav-links">
          <a href="#method" onClick={view !== "home" ? goHome : undefined}>Method</a>
          <a href="#about" onClick={view !== "home" ? goHome : undefined}>About</a>
          <button className="btn btn-ghost btn-sm" onClick={openModal}>
            Analyse
          </button>
        </nav>
      </header>

      <main>
        {view === "home" && <Home onAnalyse={openModal} />}
        {view === "result" && analysis && (
          <Result analysis={analysis} onAnalyseAnother={openModal} onHome={goHome} />
        )}
      </main>

      <footer className="footer">
        <span>Image-Based &amp; Feature-Based Detection of Malicious QR Codes</span>
        <span className="muted">Techno Main Salt Lake · CSE (Cyber Security) · 2026</span>
      </footer>

      {modalOpen && (
        <AnalyzeModal onClose={() => setModalOpen(false)} onComplete={handleComplete} />
      )}
    </div>
  );
}
