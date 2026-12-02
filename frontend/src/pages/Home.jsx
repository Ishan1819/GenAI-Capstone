import { useState } from "react";
import {
  Bot, Brain, Cloud, Code, ExternalLink, FileText, Hammer, ListChecks, MapPin, Route, Search, Send, Shield, Users,
} from "lucide-react";
import { CHAPTERS, DOMAINS, LEADERS, MODEL_STEPS, QUARTERS, SITE, WHY } from "../data/isdic.js";
import { askUrl, go } from "../router.js";

export const DOMAIN_ICONS = { cyber: Shield, aiml: Brain, cloud: Cloud, dev: Code };

const TOOLS = [
  { to: "/assistant", icon: Bot, title: "Ask the assistant", text: "Answers from ISDIC's own pages, with the source of every claim." },
  { to: "/search", icon: Search, title: "Search the community", text: "Type “beginner cyber events in Pune next month” and get matching members and events." },
  { to: "/path", icon: Route, title: "Plan your learning path", text: "A roadmap through your track's curriculum that skips what you already know." },
  { to: "/quiz", icon: ListChecks, title: "Take a skill quiz", text: "Five questions from your level's curriculum, with explanations." },
  { to: "/projects", icon: Hammer, title: "Find project ideas", text: "Portfolio projects that use your track's tools and fit your level." },
  { to: "/resume", icon: FileText, title: "Check your resume", text: "See your best-fit domain and level, and the skills to build next." },
  { to: "/for-you", icon: Users, title: "See who and what to meet", text: "Peers, events and modules picked for your profile, each with the reason." },
];

const SUGGESTIONS = ["Is ISDIC free for students?", "How do I join the Pune chapter?", "What does the cloud track cover?"];

// Domain keys used in QUARTERS rows, mapped to the domain records
const QUARTER_KEYS = { Cyber: "cyber", "AI & ML": "aiml", Cloud: "cloud", Dev: "dev" };

function Specimen() {
  return (
    <figure className="specimen" aria-label="Example of a sourced answer">
      <figcaption className="specimen-q">What is ISDIC and who is it for?</figcaption>
      <p className="specimen-a">
        <mark>ISDIC sets up free skill development centres inside partner colleges</mark>
        <sup className="cite static">1</sup>, focusing on tier-2 and tier-3 cities. Students join one of four
        communities and <mark>follow a year-long plan with three levels</mark><sup className="cite static">2</sup>.
      </p>
      <ol className="specimen-sources">
        <li><span>Skill-as-a-Service</span><small>isdic.in</small></li>
        <li><span>Community curriculum</span><small>isdic.in/curriculum</small></li>
      </ol>
      <p className="specimen-note">
        Questions the sources can't answer are passed to the ISDIC team instead of getting a guess.
      </p>
    </figure>
  );
}

function Hero() {
  const [q, setQ] = useState("");
  const ask = (text) => text.trim() && go(askUrl(text.trim()).slice(1));
  return (
    <section className="hero">
      <div className="container hero-grid">
        <div className="hero-copy">
          <p className="hero-org">Industry Skill Development &amp; Innovation Cell</p>
          <h1>Ask anything about ISDIC. Every answer shows its source.</h1>
          <p className="lead">
            Domains, levels, events, chapters, how to join. The assistant reads ISDIC's own pages and community
            records, and tells you where each fact came from.
          </p>
          <form className="ask-box" onSubmit={(e) => { e.preventDefault(); ask(q); }}>
            <label htmlFor="hero-ask" className="sr-only">Your question</label>
            <input id="hero-ask" value={q} onChange={(e) => setQ(e.target.value)}
              placeholder="Ask about domains, levels, events or chapters" />
            <button type="submit" disabled={!q.trim()}><Send size={17} /> Ask</button>
          </form>
          <div className="suggest">
            <span className="muted small">Try</span>
            {SUGGESTIONS.map((s) => <button key={s} type="button" className="chip" onClick={() => ask(s)}>{s}</button>)}
          </div>
        </div>
        <Specimen />
      </div>
    </section>
  );
}

export default function Home() {
  return (
    <>
      <Hero />

      <section className="section">
        <div className="container split">
          <div className="section-head">
            <h2>What you can do here</h2>
            <p className="lead">Every tool reads the same ISDIC knowledge base, so a learning path, a quiz and an answer all agree with the curriculum.</p>
          </div>
          <ul className="tool-index">
            {TOOLS.map(({ to, icon: Icon, title, text }) => (
              <li key={to}>
                <a href={`#${to}`}>
                  <Icon size={20} aria-hidden="true" />
                  <span><b>{title}</b><span className="muted">{text}</span></span>
                </a>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section className="section alt">
        <div className="container">
          <div className="section-head">
            <h2>Four domain communities</h2>
            <p className="lead">Each runs a published year: three levels, a flagship event and defined outcomes.</p>
          </div>
          <div className="domain-grid">
            {DOMAINS.map((d) => {
              const Icon = DOMAIN_ICONS[d.id];
              return (
                <a key={d.id} href={`#/domains/${d.id}`} className="domain-card" style={{ "--c": d.color }}>
                  <span className="domain-title-row">
                    <span className="domain-icon"><Icon size={20} /></span>
                    <h3>{d.community}</h3>
                  </span>
                  <p>{d.tagline}</p>
                  <ol className="level-steps" aria-label="Levels">
                    {d.levels.map((l) => <li key={l.name}><b>{l.name}</b><small>{l.months}</small></li>)}
                  </ol>
                  <span className="more">See the year's plan</span>
                </a>
              );
            })}
          </div>
        </div>
      </section>

      <section className="section">
        <div className="container">
          <div className="section-head">
            <h2>How a college joins</h2>
          </div>
          <ol className="timeline">
            {MODEL_STEPS.map((s) => (
              <li key={s.title}><h3>{s.title}</h3><p className="muted">{s.text}</p></li>
            ))}
          </ol>
          <div className="why-grid">
            {WHY.map((w) => (
              <div key={w.title}><h4>{w.title}</h4><p className="muted">{w.text}</p></div>
            ))}
          </div>
        </div>
      </section>

      <section className="section alt">
        <div className="container">
          <div className="section-head">
            <h2>What runs across the year</h2>
            <p className="lead">The plan every chapter works to, quarter by quarter.</p>
          </div>
          <div className="table-scroll">
            <table className="year-table">
              <thead>
                <tr><th scope="col">Domain</th>{QUARTERS.map((q) => <th scope="col" key={q.name}>{q.name}<small>{q.months}</small></th>)}</tr>
              </thead>
              <tbody>
                {QUARTERS[0].items.map(([dom]) => {
                  const d = DOMAINS.find((x) => x.id === QUARTER_KEYS[dom]);
                  return (
                    <tr key={dom} style={{ "--c": d?.color }}>
                      <th scope="row"><a href={`#/domains/${d?.id}`}>{d?.name || dom}</a></th>
                      {QUARTERS.map((q) => <td key={q.name}>{q.items.find(([k]) => k === dom)?.[1]}</td>)}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      <section className="section">
        <div className="container two-col">
          <div>
            <h2><MapPin size={22} aria-hidden="true" className="h-icon" /> Chapters</h2>
            <div className="chapter-active">
              <span className="pill live">Active</span>
              <h3>{CHAPTERS.active.city} Tech Chapter</h3>
              <p className="muted small">{CHAPTERS.active.city}, {CHAPTERS.active.state}. Chapter lead: {CHAPTERS.active.lead}</p>
              <p>{CHAPTERS.active.text}</p>
              <a className="btn ghost" href={askUrl("How do I join the Pune chapter?")}>Ask how to join</a>
            </div>
            <p className="muted small planned-label">Planned next</p>
            <div className="chips">
              {CHAPTERS.planned.map(([c, s]) => <span key={c} className="chip static">{c}, {s}</span>)}
            </div>
          </div>
          <div>
            <h2>Industry advisors</h2>
            <ul className="leader-grid">
              {LEADERS.map((l) => (
                <li key={l.name} className="leader">
                  <span className="avatar" aria-hidden="true">{l.name.split(" ").map((p) => p[0]).join("")}</span>
                  <div><b>{l.name}</b><p className="small muted">{l.role}</p><p className="small">{l.area}</p></div>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      <section className="section">
        <div className="container">
          <div className="cta">
            <div>
              <h2>Bring ISDIC to your campus</h2>
              <p>Free for students and partner colleges. The college provides the space; ISDIC brings the curriculum, mentors and community.</p>
            </div>
            <div className="cta-actions">
              <a className="btn light" href={`${SITE}/get-involved`} target="_blank" rel="noreferrer">Get involved <ExternalLink size={14} /></a>
              <a className="btn outline-light" href={askUrl("How can my college partner with ISDIC?")}>Ask how partnering works</a>
            </div>
          </div>
        </div>
      </section>
    </>
  );
}
