from pathlib import Path

FILES = {}

FILES["src/services/api.js"] = r"""const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export async function askQuestion(question, history) {
  const response = await fetch(`${API_URL}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, history }),
  });
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(typeof error.detail === "string" ? error.detail : "Something went wrong. Please try again.");
  }
  return response.json();
}
"""

FILES["src/components/Message.jsx"] = r"""export default function Message({ role, text, sources = [] }) {
  return (
    <div className={`message ${role}`}>
      <p>{text}</p>
      {sources.length > 0 && (
        <div className="sources">
          <strong>Sources</strong>
          {sources.map((s, i) => (
            <details key={i}>
              <summary>{s.source} (page {s.page})</summary>
              <pre>{s.text}</pre>
            </details>
          ))}
        </div>
      )}
    </div>
  );
}
"""

FILES["src/pages/ChatPage.jsx"] = r"""import { useEffect, useRef, useState } from "react";
import Message from "../components/Message";
import { askQuestion } from "../services/api";

const EXAMPLES = [
  "What is the foreclosure charge if I close my loan in 18 months?",
  "What is the daily UPI limit?",
  "What is the late fee on my card if I owe ₹3,000?",
];

export default function ChatPage() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const end = useRef(null);

  useEffect(() => end.current?.scrollIntoView({ behavior: "smooth" }), [messages, loading]);

  async function send(text) {
    const question = text.trim();
    if (question.length < 2 || loading) return;
    // Standalone versions of earlier questions, so follow-ups keep their topic.
    const history = messages.filter((m) => m.query).map((m) => m.query);
    setMessages((old) => [...old, { role: "user", text: question }]);
    setInput("");
    setLoading(true);
    try {
      const data = await askQuestion(question, history);
      setMessages((old) => [...old, { role: "bot", text: data.answer, sources: data.sources, query: data.search_query }]);
    } catch (error) {
      const text = error instanceof TypeError ? "Cannot reach the server." : error.message;
      setMessages((old) => [...old, { role: "bot error", text }]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <main>
      <header>
        <h1>FinBase Support Assistant</h1>
        <button onClick={() => setMessages([])} disabled={loading}>New chat</button>
      </header>

      <section className="chat">
        {messages.length === 0 && (
          <div className="empty">
            <p>Ask about loans, cards, savings, deposits, payments or KYC.</p>
            {EXAMPLES.map((e) => <button key={e} onClick={() => send(e)}>{e}</button>)}
          </div>
        )}
        {messages.map((m, i) => <Message key={i} {...m} />)}
        {loading && <div className="message bot">Searching the policy documents...</div>}
        <div ref={end} />
      </section>

      <form onSubmit={(e) => { e.preventDefault(); send(input); }}>
        <input value={input} maxLength={500} placeholder="Type your question"
               aria-label="Your question" onChange={(e) => setInput(e.target.value)} />
        <button disabled={loading || input.trim().length < 2}>Send</button>
      </form>
    </main>
  );
}
"""

FILES["src/App.jsx"] = r"""import ChatPage from "./pages/ChatPage";

export default function App() {
  return <ChatPage />;
}
"""

FILES["src/index.css"] = r"""* { box-sizing: border-box; }
body { margin: 0; font-family: system-ui, sans-serif; background: #f4f6f8; color: #17202a; }
main { max-width: 760px; margin: 0 auto; height: 100dvh; display: flex; flex-direction: column; padding: 0 16px; }
header { display: flex; justify-content: space-between; align-items: center; gap: 12px; }
h1 { font-size: 1.25rem; }
button { border: 1px solid #c9d1d9; background: #fff; color: inherit; border-radius: 8px; padding: 10px 14px; cursor: pointer; font: inherit; }
button:disabled { opacity: 0.5; cursor: default; }
.chat { flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: 12px; padding: 8px 0; }
.empty { display: flex; flex-direction: column; gap: 8px; }
.empty button { text-align: left; }
.message { background: #fff; border: 1px solid #e1e6eb; border-radius: 12px; padding: 0 14px; max-width: 90%; }
.message.bot:not(:has(p)) { padding: 14px; }
.message p { white-space: pre-wrap; line-height: 1.5; }
.message.user { align-self: flex-end; background: #0b5cad; border-color: #0b5cad; color: #fff; }
.message.error { border-color: #c0392b; color: #a93226; }
.sources { border-top: 1px solid #e1e6eb; padding: 10px 0; font-size: 0.875rem; }
details { margin-top: 6px; }
summary { cursor: pointer; color: #0b5cad; }
pre { white-space: pre-wrap; overflow-wrap: anywhere; background: #f4f6f8; padding: 8px; border-radius: 8px; }
form { display: flex; gap: 8px; padding: 12px 0; }
input { flex: 1; min-width: 0; padding: 10px 12px; border: 1px solid #c9d1d9; border-radius: 8px; font: inherit; }
"""

for name, text in FILES.items():
    path = Path("frontend") / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    print("wrote", path)