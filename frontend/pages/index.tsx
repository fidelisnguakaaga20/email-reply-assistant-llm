import { useMemo, useState, FormEvent } from "react";

type Tone = "neutral" | "friendly" | "firm";
type KBMode = "off" | "on";

type Citation = { source: "kb"; id: string; snippet: string };

type DraftResponse = {
  reply_subject: string;
  reply_body: string;
  tone: Tone;
  language: "en";
  needs_human_review: boolean;
  safety_flags: string[];
  citations: Citation[];
  meta: { latency_ms: number; model: string; kb_used: boolean };
};

const API_BASE_URL =
  process.env.NEXT_PUBLIC_BACKEND_URL || "http://127.0.0.1:8000";

export default function Home() {
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [tone, setTone] = useState<Tone>("friendly");
  const [kbMode, setKbMode] = useState<KBMode>("off");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [resp, setResp] = useState<DraftResponse | null>(null);

  const hasCitations = useMemo(
    () => (resp?.citations?.length || 0) > 0,
    [resp]
  );

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setResp(null);

    try {
      const res = await fetch(`${API_BASE_URL}/draft`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          subject,
          body,
          tone,
          kb_mode: kbMode,
        }),
      });

      if (!res.ok) {
        const t = await res.text();
        throw new Error(`Request failed: ${res.status} ${t}`);
      }

      const data = (await res.json()) as DraftResponse;
      setResp(data);
    } catch (err) {
      if (err instanceof Error) setError(err.message);
      else setError("Something went wrong");
    } finally {
      setLoading(false);
    }
  };

  const copyReply = async () => {
    if (!resp) return;
    const text = `Subject: ${resp.reply_subject}\n\n${resp.reply_body}`;
    await navigator.clipboard.writeText(text);
    alert("Copied draft to clipboard.");
  };

  const reset = () => {
    setSubject("");
    setBody("");
    setTone("friendly");
    setKbMode("off");
    setResp(null);
    setError(null);
  };

  // =============================
  // CONTRAST-SAFE STYLES (FIX)
  // =============================
  const colors = {
    pageBg: "#0b1120",
    cardBg: "#ffffff",
    text: "#0f172a",
    textMuted: "#475569",
    border: "#e5e7eb",
    inputBg: "#ffffff",
    inputText: "#0f172a", // // FIX: force readable text
    placeholder: "#94a3b8",
    panelBg: "#f8fafc",
    dangerBg: "#fff1f2",
    dangerBorder: "#fecaca",
    dangerText: "#9f1239",
    buttonBg: "#111827",
    buttonBgDisabled: "#9ca3af",
  };

  const inputStyle: React.CSSProperties = {
    width: "100%",
    padding: "0.6rem 0.85rem",
    borderRadius: "10px",
    border: `1px solid ${colors.border}`,
    fontSize: "0.92rem",
    backgroundColor: colors.inputBg,
    color: colors.inputText, // // FIX
    outline: "none",
  };

  const labelStyle: React.CSSProperties = {
    display: "block",
    fontSize: "0.85rem",
    marginBottom: "0.25rem",
    fontWeight: 800,
    color: colors.text, // // FIX
  };

  return (
    <main
      style={{
        minHeight: "100vh",
        display: "flex",
        justifyContent: "center",
        alignItems: "flex-start",
        padding: "2rem",
        backgroundColor: colors.pageBg,
        color: colors.text, // // FIX
      }}
    >
      <div
        style={{
          width: "100%",
          maxWidth: "1100px",
          backgroundColor: colors.cardBg,
          borderRadius: "16px",
          padding: "1.75rem",
          boxShadow: "0 10px 30px rgba(15,23,42,0.35)",
          display: "grid",
          gap: "1.25rem",
          gridTemplateColumns: "1.1fr 0.9fr",
          alignItems: "start",
          color: colors.text, // // FIX
        }}
      >
        {/* Left */}
        <section style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
          <h1 style={{ fontSize: "1.7rem", fontWeight: 900, color: colors.text, margin: 0 }}>
            Email Reply Assistant (Draft Only)
          </h1>

          <p style={{ fontSize: "0.92rem", color: colors.textMuted, marginTop: 0 }}>
            Generates a <b>safe, editable draft</b>. Always requires human review.
          </p>

          <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: "0.9rem" }}>
            <div>
              <label style={labelStyle}>Email Subject</label>
              <input
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                required
                style={inputStyle}
                placeholder="Refund request"
              />
            </div>

            <div>
              <label style={labelStyle}>Email Body</label>
              <textarea
                value={body}
                onChange={(e) => setBody(e.target.value)}
                required
                rows={9}
                style={{
                  ...inputStyle,
                  resize: "vertical",
                  whiteSpace: "pre-wrap",
                  lineHeight: 1.45,
                }}
                placeholder="I was charged twice on my invoice. Please refund."
              />
            </div>

            <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap" }}>
              <div style={{ flex: 1, minWidth: 180 }}>
                <label style={labelStyle}>Tone</label>
                <select
                  value={tone}
                  onChange={(e) => setTone(e.target.value as Tone)}
                  style={{
                    ...inputStyle,
                    backgroundColor: colors.panelBg,
                    cursor: "pointer",
                  }}
                >
                  <option value="friendly">friendly</option>
                  <option value="neutral">neutral</option>
                  <option value="firm">firm</option>
                </select>
              </div>

              <div style={{ flex: 1, minWidth: 180 }}>
                <label style={labelStyle}>KB Mode (RAG)</label>
                <select
                  value={kbMode}
                  onChange={(e) => setKbMode(e.target.value as KBMode)}
                  style={{
                    ...inputStyle,
                    backgroundColor: colors.panelBg,
                    cursor: "pointer",
                  }}
                >
                  <option value="off">off</option>
                  <option value="on">on</option>
                </select>
              </div>
            </div>

            <button
              type="submit"
              disabled={loading || !subject.trim() || !body.trim()}
              style={{
                marginTop: "0.6rem",
                padding: "0.75rem 1rem",
                borderRadius: "999px",
                border: "none",
                backgroundColor: loading ? colors.buttonBgDisabled : colors.buttonBg,
                color: "#ffffff",
                fontWeight: 800,
                fontSize: "0.95rem",
                cursor: loading ? "not-allowed" : "pointer",
              }}
            >
              {loading ? "Generating..." : "Generate Draft"}
            </button>

            {error && <p style={{ color: "#b91c1c", fontSize: "0.9rem", margin: 0 }}>Error: {error}</p>}
          </form>

          <div style={{ display: "flex", gap: "0.6rem", flexWrap: "wrap" }}>
            <button
              type="button"
              onClick={copyReply}
              disabled={!resp}
              style={{
                padding: "0.55rem 1rem",
                borderRadius: "999px",
                border: `1px solid ${colors.border}`,
                backgroundColor: resp ? colors.buttonBg : colors.buttonBgDisabled,
                color: "#fff",
                fontWeight: 700,
                cursor: resp ? "pointer" : "not-allowed",
              }}
            >
              Copy Reply
            </button>

            <button
              type="button"
              onClick={reset}
              style={{
                padding: "0.55rem 1rem",
                borderRadius: "999px",
                border: `1px solid ${colors.border}`,
                backgroundColor: "#fff",
                color: colors.text,
                fontWeight: 700,
                cursor: "pointer",
              }}
            >
              Reset
            </button>
          </div>
        </section>

        {/* Right */}
        <section
          style={{
            borderLeft: `1px solid ${colors.border}`,
            paddingLeft: "1.25rem",
            display: "flex",
            flexDirection: "column",
            gap: "0.75rem",
            color: colors.text,
          }}
        >
          <h2 style={{ fontSize: "1.15rem", fontWeight: 900, margin: 0, color: colors.text }}>
            Draft Output (Strict JSON)
          </h2>

          {!resp && <p style={{ color: colors.textMuted, margin: 0 }}>Generate a draft to see results.</p>}

          {resp && (
            <>
              <div style={{ fontSize: "0.85rem", color: colors.textMuted }}>
                <b>Model:</b> {resp.meta.model} • <b>Latency:</b> {resp.meta.latency_ms}ms • <b>KB:</b>{" "}
                {resp.meta.kb_used ? "used" : "off"} • <b>Human review:</b>{" "}
                {resp.needs_human_review ? "required" : "no"}
              </div>

              {resp.safety_flags?.length > 0 && (
                <div
                  style={{
                    border: `1px solid ${colors.dangerBorder}`,
                    backgroundColor: colors.dangerBg,
                    borderRadius: 12,
                    padding: "0.75rem",
                  }}
                >
                  <b style={{ color: colors.dangerText }}>Safety flags</b>
                  <ul style={{ margin: "0.5rem 0 0 1.2rem" }}>
                    {resp.safety_flags.map((f) => (
                      <li key={f} style={{ fontSize: "0.95rem", color: colors.dangerText }}>
                        {f}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              <div>
                <label style={{ ...labelStyle, fontSize: "0.82rem" }}>Reply Subject</label>
                <input readOnly value={resp.reply_subject} style={inputStyle} />
              </div>

              <div>
                <label style={{ ...labelStyle, fontSize: "0.82rem" }}>Reply Body</label>
                <textarea
                  readOnly
                  value={resp.reply_body}
                  rows={12}
                  style={{
                    ...inputStyle,
                    resize: "vertical",
                    whiteSpace: "pre-wrap",
                    lineHeight: 1.45,
                  }}
                />
              </div>

              <details style={{ border: `1px solid ${colors.border}`, borderRadius: 12, padding: "0.7rem" }}>
                <summary style={{ cursor: "pointer", fontWeight: 900, color: colors.text }}>
                  Citations {hasCitations ? `(${resp.citations.length})` : "(0)"}
                </summary>

                {!hasCitations && <div style={{ color: colors.textMuted, marginTop: 8 }}>No KB citations.</div>}

                {hasCitations && (
                  <ul style={{ margin: "0.75rem 0 0 1.2rem", color: colors.text }}>
                    {resp.citations.map((c) => (
                      <li key={c.id} style={{ marginBottom: 10 }}>
                        <b>{c.id}</b>: {c.snippet}
                      </li>
                    ))}
                  </ul>
                )}
              </details>
            </>
          )}
        </section>
      </div>

      {/* FIX: force readable placeholder color */}
      <style jsx global>{`
        input::placeholder,
        textarea::placeholder {
          color: ${colors.placeholder};
          opacity: 1;
        }
        @media (max-width: 980px) {
          main > div {
            grid-template-columns: 1fr !important;
          }
          section[style*="borderLeft"] {
            border-left: none !important;
            padding-left: 0 !important;
            border-top: 1px solid ${colors.border};
            padding-top: 1rem;
          }
        }
      `}</style>
    </main>
  );
}
