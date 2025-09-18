import React, { useState } from "react";

export default function App() {
  const [prompt, setPrompt] = useState("");
  const [loading, setLoading] = useState(false);
  const [resp, setResp] = useState(null);
  const [err, setErr] = useState(null);

  async function handleSend() {
    setLoading(true);
    setErr(null);
    setResp(null);
    try {
      const r = await fetch("http://localhost:5000/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt }),
      });
      const j = await r.json();
      if (!r.ok) throw new Error(j.error || JSON.stringify(j));
      setResp(j);
    } catch (e) {
      setErr(e.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={{ padding: 24, fontFamily: "system-ui, sans-serif" }}>
      <h2>💬 Employee Chatbot (safe)</h2>
      <textarea
        rows={4}
        value={prompt}
        onChange={(e) => setPrompt(e.target.value)}
        placeholder="Ask something like: Get name and salary for employee 3"
        style={{ width: "100%", marginBottom: 12, padding: 8 }}
      />
      <div style={{ display: "flex", gap: 8 }}>
        <button onClick={handleSend} disabled={loading || !prompt}>
          {loading ? "Thinking…" : "Send"}
        </button>
        <button
          onClick={() =>
            setPrompt("Get name and salary for employee 3")
          }
        >
          Example Prompt
        </button>
      </div>

      {err && <div style={{ color: "crimson", marginTop: 16 }}>❌ {err}</div>}

      {resp && (
        <div style={{ marginTop: 24 }}>
          <h3>AST (Structured Query)</h3>
          <pre
            style={{
              background: "#f7f7f7",
              padding: "12px",
              borderRadius: "8px",
              overflowX: "auto",
            }}
          >
            {JSON.stringify(resp.ast, null, 2)}
          </pre>

          <h3>Results</h3>
          <pre
            style={{
              background: "#eef",
              padding: "12px",
              borderRadius: "8px",
              overflowX: "auto",
            }}
          >
            {JSON.stringify(resp.results, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}
