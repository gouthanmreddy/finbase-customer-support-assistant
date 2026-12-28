import { useEffect, useRef, useState } from "react";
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
