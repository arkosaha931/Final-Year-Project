const API_BASE = import.meta.env.VITE_API_BASE ?? "";

export async function analyzeQR(file) {
  const body = new FormData();
  body.append("file", file);

  let res;
  try {
    res = await fetch(`${API_BASE}/api/analyze`, { method: "POST", body });
  } catch {
    throw new Error("Cannot reach the backend. Is it running?");
  }
  if (!res.ok) {
    const err = await res.json().catch(() => null);
    throw new Error(err?.detail || `Backend error (${res.status}). Is it running? Check its terminal.`);
  }
  return { ...(await res.json()), demo: false };
}