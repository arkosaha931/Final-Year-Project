// Classifies a decoded QR payload into a type the UI can display nicely.

export function classifyPayload(raw) {
  if (!raw) return { type: "unknown", label: "Undecodable", fields: [] };
  const text = raw.trim();

  if (/^upi:\/\//i.test(text)) {
    const params = parseQuery(text.split("?")[1] || "");
    return {
      type: "upi",
      label: "UPI Payment",
      fields: [
        ["Payee VPA", params.pa],
        ["Payee name", params.pn],
        ["Amount", params.am ? `₹ ${params.am}` : undefined],
        ["Note", params.tn],
      ].filter(([, v]) => v),
    };
  }

  if (/^WIFI:/i.test(text)) {
    const get = (k) => (text.match(new RegExp(`${k}:([^;]*)`, "i")) || [])[1];
    return {
      type: "wifi",
      label: "Wi-Fi Network",
      fields: [
        ["SSID", get("S")],
        ["Security", get("T") || "None"],
        ["Hidden", get("H") === "true" ? "Yes" : undefined],
      ].filter(([, v]) => v),
    };
  }

  if (/^(https?:\/\/|www\.)/i.test(text)) {
    try {
      const url = new URL(text.startsWith("http") ? text : `http://${text}`);
      return {
        type: "url",
        label: "Web Link",
        fields: [
          ["Domain", url.hostname],
          ["Protocol", url.protocol.replace(":", "").toUpperCase()],
          ["Path", url.pathname !== "/" ? url.pathname : undefined],
        ].filter(([, v]) => v),
      };
    } catch {
      /* fall through */
    }
  }

  if (/^(mailto:|MATMSG:)/i.test(text)) return { type: "email", label: "Email", fields: [] };
  if (/^(tel:|sms:|SMSTO:)/i.test(text)) return { type: "phone", label: "Phone / SMS", fields: [] };
  if (/^BEGIN:VCARD/i.test(text)) return { type: "contact", label: "Contact Card", fields: [] };

  return { type: "text", label: "Plain Text", fields: [] };
}

function parseQuery(q) {
  return Object.fromEntries(
    q.split("&").filter(Boolean).map((p) => {
      const [k, v = ""] = p.split("=");
      return [k.toLowerCase(), decodeURIComponent(v.replace(/\+/g, " "))];
    })
  );
}
