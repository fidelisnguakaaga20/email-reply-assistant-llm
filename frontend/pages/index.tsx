import { useState, FormEvent } from "react";

type Tone = "neutral" | "friendly" | "formal";

type EmailReplyResponse = {
  reply: string;
  matched_context?: string | null;
};

const API_BASE_URL = "http://127.0.0.1:8000";

const Home = () => {
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [tone, setTone] = useState<Tone>("friendly");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [reply, setReply] = useState<string>("");
  const [matchedContext, setMatchedContext] = useState<string | null>(null);
  const [copyLabel, setCopyLabel] = useState<"Copy reply" | "Copied!">(
    "Copy reply"
  );

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setReply("");
    setMatchedContext(null);
    setCopyLabel("Copy reply");

    try {
      const res = await fetch(`${API_BASE_URL}/suggest-reply`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          subject,
          body,
          tone,
          thread_history: [],
        }),
      });

      if (!res.ok) {
        throw new Error(`Request failed with status ${res.status}`);
      }

      const data: EmailReplyResponse = await res.json();
      setReply(data.reply);
      setMatchedContext(data.matched_context ?? null);
    } catch (err) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("Something went wrong");
      }
    } finally {
      setLoading(false);
    }
  };

  const handleCopyReply = async () => {
    if (!reply) return;
    try {
      await navigator.clipboard.writeText(reply);
      setCopyLabel("Copied!");
      setTimeout(() => setCopyLabel("Copy reply"), 1500);
    } catch (err) {
      console.error("Failed to copy reply", err);
    }
  };

  return (
    <main
      style={{
        minHeight: "100vh",
        display: "flex",
        justifyContent: "center",
        alignItems: "flex-start",
        padding: "2rem",
        backgroundColor: "#0b1120",
      }}
    >
      <div
        style={{
          width: "100%",
          maxWidth: "980px",
          backgroundColor: "#ffffff",
          borderRadius: "16px",
          padding: "1.75rem",
          boxShadow: "0 10px 30px rgba(15,23,42,0.35)",
          display: "grid",
          gap: "1.75rem",
          gridTemplateColumns: "1.1fr 0.9fr",
        }}
      >
        {/* Left: form */}
        <section
          style={{
            display: "flex",
            flexDirection: "column",
            gap: "1rem",
            color: "#0f172a",
          }}
        >
          <h1
            style={{
              fontSize: "1.7rem",
              fontWeight: 700,
              color: "#020617",
            }}
          >
            Email Reply Assistant
          </h1>
          <p style={{ fontSize: "0.92rem", color: "#4b5563" }}>
            Paste the email you received, pick a tone, and get a clean reply you
            can copy back into Gmail, Outlook, or any inbox.
          </p>

          <form
            onSubmit={handleSubmit}
            style={{ display: "flex", flexDirection: "column", gap: "0.9rem" }}
          >
            <div>
              <label
                htmlFor="subject"
                style={{
                  display: "block",
                  fontSize: "0.85rem",
                  marginBottom: "0.25rem",
                  color: "#111827",
                  fontWeight: 600,
                }}
              >
                Email Subject
              </label>
              <input
                id="subject"
                type="text"
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                required
                style={{
                  width: "100%",
                  padding: "0.55rem 0.8rem",
                  borderRadius: "10px",
                  border: "1px solid #d1d5db",
                  fontSize: "0.9rem",
                  outline: "none",
                }}
              />
            </div>

            <div>
              <label
                htmlFor="body"
                style={{
                  display: "block",
                  fontSize: "0.85rem",
                  marginBottom: "0.25rem",
                  color: "#111827",
                  fontWeight: 600,
                }}
              >
                Email Body (what they wrote)
              </label>
              <textarea
                id="body"
                value={body}
                onChange={(e) => setBody(e.target.value)}
                required
                rows={8}
                style={{
                  width: "100%",
                  padding: "0.55rem 0.8rem",
                  borderRadius: "10px",
                  border: "1px solid #d1d5db",
                  fontSize: "0.9rem",
                  resize: "vertical",
                  outline: "none",
                }}
              />
            </div>

            <div>
              <label
                htmlFor="tone"
                style={{
                  display: "block",
                  fontSize: "0.85rem",
                  marginBottom: "0.25rem",
                  color: "#111827",
                  fontWeight: 600,
                }}
              >
                Tone
              </label>
              <select
                id="tone"
                value={tone}
                onChange={(e) => setTone(e.target.value as Tone)}
                style={{
                  width: "100%",
                  padding: "0.5rem 0.8rem",
                  borderRadius: "10px",
                  border: "1px solid #d1d5db",
                  fontSize: "0.9rem",
                  backgroundColor: "#f9fafb",
                  outline: "none",
                }}
              >
                <option value="friendly">Friendly</option>
                <option value="neutral">Neutral</option>
                <option value="formal">Formal</option>
              </select>
            </div>

            <button
              type="submit"
              disabled={loading}
              style={{
                marginTop: "0.75rem",
                padding: "0.7rem 1rem",
                borderRadius: "999px",
                border: "none",
                backgroundColor: loading ? "#9ca3af" : "#111827",
                color: "#ffffff",
                fontWeight: 600,
                fontSize: "0.95rem",
                cursor: loading ? "not-allowed" : "pointer",
              }}
            >
              {loading ? "Generating..." : "Generate Reply"}
            </button>

            {error && (
              <p style={{ color: "#b91c1c", fontSize: "0.85rem" }}>
                Error: {error}
              </p>
            )}
          </form>
        </section>

        {/* Right: suggested reply */}
        <section
          style={{
            borderLeft: "1px solid #e5e7eb",
            paddingLeft: "1.5rem",
            display: "flex",
            flexDirection: "column",
            color: "#020617",
          }}
        >
          <h2
            style={{
              fontSize: "1.15rem",
              fontWeight: 600,
              marginBottom: "0.4rem",
              color: "#020617",
            }}
          >
            Suggested Reply
          </h2>
          <p
            style={{
              fontSize: "0.85rem",
              color: "#4b5563",
              marginBottom: "0.75rem",
            }}
          >
            Once generated, copy this into your inbox, adjust any details, and
            send.
          </p>

          {matchedContext && (
            <p
              style={{
                fontSize: "0.8rem",
                color: "#6b7280",
                marginBottom: "0.5rem",
              }}
            >
              Using similar past email: <strong>{matchedContext}</strong>
            </p>
          )}

          <div
            style={{
              flex: 1,
              borderRadius: "10px",
              border: "1px solid #e5e7eb",
              padding: "0.85rem",
              backgroundColor: "#f9fafb",
              whiteSpace: "pre-wrap",
              fontSize: "0.9rem",
              fontFamily:
                "system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
              color: "#111827",
              marginBottom: "0.75rem",
            }}
          >
            {reply
              ? reply
              : "Fill the form on the left and click “Generate Reply” to see the suggested email here."}
          </div>

          <button
            type="button"
            onClick={handleCopyReply}
            disabled={!reply}
            style={{
              alignSelf: "flex-start",
              padding: "0.45rem 0.9rem",
              borderRadius: "999px",
              border: "none",
              backgroundColor: reply ? "#0f172a" : "#9ca3af",
              color: "#ffffff",
              fontSize: "0.85rem",
              fontWeight: 500,
              cursor: reply ? "pointer" : "not-allowed",
            }}
          >
            {copyLabel}
          </button>
        </section>
      </div>
    </main>
  );
};

export default Home;
