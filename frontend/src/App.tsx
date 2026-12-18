import { useState } from "react";
import { streamChat } from "./api";

type Source = {
  id: number;
  source: string;
  chunk: number;
  score: number;
  text: string;
};
type Msg = { role: "user" | "assistant"; content: string; sources?: Source[] };

export default function App() {
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [tenant, setTenant] = useState("default");
  const [hybrid, setHybrid] = useState(true);

  async function send() {
    if (!input.trim() || loading) return;
    const q = input.trim();
    setInput("");
    setLoading(true);
    setMessages((m) => [
      ...m,
      { role: "user", content: q },
      { role: "assistant", content: "" },
    ]);

    const history = messages.map(({ role, content }) => ({ role, content }));

    try {
      for await (const ev of streamChat(q, history, tenant, hybrid)) {
        if (ev.event === "sources") {
          setMessages((m) => {
            const copy = [...m];
            copy[copy.length - 1] = {
              ...copy[copy.length - 1],
              sources: ev.data,
            };
            return copy;
          });
        } else if (ev.event === "message" && ev.data.delta) {
          setMessages((m) => {
            const copy = [...m];
            const last = copy[copy.length - 1];
            copy[copy.length - 1] = {
              ...last,
              content: last.content + ev.data.delta,
            };
            return copy;
          });
        } else if (ev.event === "error") {
          setMessages((m) => {
            const copy = [...m];
            const last = copy[copy.length - 1];
            copy[copy.length - 1] = {
              ...last,
              content: last.content + `\n\n⚠️ ${ev.data.error}`,
            };
            return copy;
          });
        }
      }
    } catch (err) {
      setMessages((m) => {
        const copy = [...m];
        const last = copy[copy.length - 1];
        copy[copy.length - 1] = {
          ...last,
          content: last.content + `\n\n⚠️ ${String(err)}`,
        };
        return copy;
      });
    } finally {
      setLoading(false);
    }
  }

  return (
    <div
      style={{
        maxWidth: 900,
        margin: "2rem auto",
        fontFamily: "system-ui",
        padding: "0 1rem",
      }}
    >
      <h1>AskMyDocs (Qdrant)</h1>

      <div
        style={{
          display: "flex",
          gap: "1rem",
          marginBottom: "1rem",
          fontSize: 14,
        }}
      >
        <label>
          Tenant:{" "}
          <input
            value={tenant}
            onChange={(e) => setTenant(e.target.value)}
            style={{ marginLeft: 4 }}
          />
        </label>
        <label>
          <input
            type="checkbox"
            checked={hybrid}
            onChange={(e) => setHybrid(e.target.checked)}
          />{" "}
          hybrid
        </label>
      </div>

      <div
        style={{
          display: "flex",
          flexDirection: "column",
          gap: "1rem",
          marginBottom: "1rem",
        }}
      >
        {messages.map((m, i) => (
          <div
            key={i}
            style={{
              border: "1px solid #ddd",
              borderRadius: 8,
              padding: "0.75rem",
              background: m.role === "user" ? "#f5f5f5" : "#fff",
            }}
          >
            <b>{m.role === "user" ? "Вы" : "Ассистент"}:</b>
            <div style={{ whiteSpace: "pre-wrap", marginTop: "0.25rem" }}>
              {m.content || (loading && i === messages.length - 1 ? "…" : "")}
            </div>
            {m.sources && m.sources.length > 0 && (
              <details style={{ marginTop: "0.5rem", fontSize: 12 }}>
                <summary>Источники ({m.sources.length})</summary>
                <ul>
                  {m.sources.map((s) => (
                    <li key={s.id}>
                      [{s.id}] {s.source} (chunk {s.chunk}, score{" "}
                      {typeof s.score === "number"
                        ? s.score.toFixed(4)
                        : s.score}
                      )
                    </li>
                  ))}
                </ul>
              </details>
            )}
          </div>
        ))}
      </div>

      <div style={{ display: "flex", gap: "0.5rem" }}>
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && send()}
          placeholder="Задайте вопрос…"
          style={{
            flex: 1,
            padding: "0.75rem",
            borderRadius: 8,
            border: "1px solid #ccc",
          }}
        />
        <button
          onClick={send}
          disabled={loading}
          style={{
            padding: "0.75rem 1.5rem",
            borderRadius: 8,
            border: "none",
            background: "#111",
            color: "#fff",
            cursor: "pointer",
          }}
        >
          {loading ? "…" : "Отправить"}
        </button>
      </div>
    </div>
  );
}