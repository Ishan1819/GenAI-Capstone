import { useEffect, useRef, useState } from "react";
import { Send } from "lucide-react";
import { api } from "../api.js";

const STARTERS = [
  "What is ISDIC and who is it for?",
  "What are the three skill levels in the AI & ML track?",
  "Is ISDIC free for students and colleges?",
  "What is the flagship event of the cloud community?",
];

// Splits "Claim one [1]. Claim two [2][3]." into highlighted claims, each followed by links to its sources
function Answer({ text, sources, id }) {
  const known = new Set((sources || []).map((s) => s.n));
  const parts = text.split(/((?:\s?\[\d+\])+)/);
  return (
    <p className="answer">
      {parts.map((part, i) => {
        const nums = [...part.matchAll(/\[(\d+)\]/g)].map((m) => Number(m[1]));
        if (nums.length && nums.every((n) => known.has(n))) {
          return nums.map((n) => (
            <a key={`${i}-${n}`} className="cite" href={`#${id}-src-${n}`}
              onClick={(e) => { e.preventDefault(); document.getElementById(`${id}-src-${n}`)?.focus(); }}
              aria-label={`Source ${n}`}>{n}</a>
          ));
        }
        const next = parts[i + 1] || "";
        const cited = /\[\d+\]/.test(next) && [...next.matchAll(/\[(\d+)\]/g)].every((m) => known.has(Number(m[1])));
        if (!cited) return <span key={i}>{part}</span>;
        const [, lead, claim] = part.match(/^([\s.,;:!?]*)([\s\S]*)$/);  // keep "." of the previous sentence unmarked
        return <span key={i}>{lead}<mark>{claim}</mark></span>;
      })}
    </p>
  );
}

function Message({ m, id, onFollowup }) {
  if (m.role === "user") return <div className="msg user">{m.text}</div>;
  return (
    <div className={`msg bot ${m.answered === false ? "unanswered" : ""}`}>
      <Answer text={m.text} sources={m.sources} id={id} />
      {m.sources?.length > 0 && (
        <ol className="sources">
          {m.sources.map((s) => (
            <li key={s.n} value={s.n}>
              <a id={`${id}-src-${s.n}`} tabIndex={-1} href={s.url || undefined} target="_blank" rel="noreferrer"
                title={s.snippet}>{s.title.replace(" | ISDIC", "")}</a>
              {!s.url && <small className="muted"> (ISDIC team answer)</small>}
            </li>
          ))}
        </ol>
      )}
      {m.followups?.length > 0 && (
        <div className="followups" aria-label="Suggested follow-up questions">
          {m.followups.map((f, i) => <button key={i} type="button" onClick={() => onFollowup(f)}>{f}</button>)}
        </div>
      )}
    </div>
  );
}

export default function Chat({ initialQuestion = "", compact = false }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const session = useRef(null);
  const asked = useRef(false);
  const end = useRef(null);

  useEffect(() => {
    if (initialQuestion && !asked.current) {
      asked.current = true;
      send(initialQuestion);
    }
  }, [initialQuestion]);

  useEffect(() => {
    end.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }, [messages, busy]);

  async function send(text) {
    text = text.trim();
    if (!text || busy) return;
    setInput("");
    setBusy(true);
    setMessages((m) => [...m, { role: "user", text }]);
    try {
      const res = await api.chat(text, session.current);
      session.current = res.session_id;
      setMessages((m) => [...m, { role: "bot", text: res.answer, answered: res.answered, sources: res.sources,
        followups: res.followups, queued: !res.answered }]);
    } catch (e) {
      setMessages((m) => [...m, { role: "bot", answered: false,
        text: /usage limit/.test(e.message) ? e.message
          : `The assistant couldn't be reached (${e.message}). Check your connection, then ask again.` }]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className={`chat ${compact ? "compact" : ""}`}>
      <div className="messages" aria-live="polite">
        {messages.length === 0 && (
          <div className="chat-empty">
            <p><b>Ask about domains, levels, events, chapters or how to join.</b><br />
              <span className="muted">Highlighted text in an answer is backed by the numbered source under it.</span></p>
            <div className="chips">
              {STARTERS.slice(0, compact ? 3 : 4).map((s) => <button key={s} className="chip" onClick={() => send(s)}>{s}</button>)}
            </div>
          </div>
        )}
        {messages.map((m, i) => <Message key={i} id={`m${i}`} m={m} onFollowup={send} />)}
        {busy && <div className="msg bot typing" role="status" aria-label="Looking through ISDIC's sources"><span /><span /><span /></div>}
        <div ref={end} />
      </div>
      <form className="chat-input" onSubmit={(e) => { e.preventDefault(); send(input); }}>
        <label htmlFor={compact ? "chat-input-w" : "chat-input"} className="sr-only">Your question</label>
        <input id={compact ? "chat-input-w" : "chat-input"} value={input} onChange={(e) => setInput(e.target.value)}
          placeholder="Ask a question" />
        <button type="submit" disabled={busy || !input.trim()} aria-label="Send"><Send size={18} /></button>
      </form>
    </section>
  );
}
