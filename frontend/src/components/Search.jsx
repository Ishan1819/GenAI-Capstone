import { useEffect, useState } from "react";
import { api } from "../api.js";

const EMPTY = { entity_type: "", domain: "", chapter: "", level: "", upcoming: false, date_from: "", date_to: "" };
const TYPE_LABEL = { member: "Member", event: "Event", page: "Page" };
const fmtDate = (iso) => new Date(`${iso}T00:00:00`).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });

function Select({ label, value, options, onChange }) {
  return (
    <label>{label}
      <select value={value} onChange={(e) => onChange(e.target.value)}>
        <option value="">Any</option>
        {options.map((o) => <option key={o} value={o}>{o}</option>)}
      </select>
    </label>
  );
}

export default function Search() {
  const [query, setQuery] = useState("");
  const [filters, setFilters] = useState(EMPTY);
  const [vocab, setVocab] = useState({ entity_types: [], domains: [], chapters: [], levels: [] });
  const [data, setData] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => { api.searchFilters().then(setVocab).catch(() => {}); }, []);
  const set = (key) => (val) => setFilters({ ...filters, [key]: val });

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const body = { query, ...filters };
      for (const k of ["date_from", "date_to"]) if (!body[k]) delete body[k];
      setData(await api.search(body));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  const u = data?.understood;
  return (
    <section>
      <form className="stack wide panel" onSubmit={submit}>
        <label htmlFor="search-q" className="sr-only">What are you looking for?</label>
        <input id="search-q" className="search-input" value={query} onChange={(e) => setQuery(e.target.value)}
          placeholder="Beginner cybersecurity events in Pune next month, or mentors who know Kubernetes" />
        <div className="filters">
          <Select label="Type" value={filters.entity_type} options={vocab.entity_types} onChange={set("entity_type")} />
          <Select label="Domain" value={filters.domain} options={vocab.domains} onChange={set("domain")} />
          <Select label="Chapter" value={filters.chapter} options={vocab.chapters} onChange={set("chapter")} />
          <Select label="Level" value={filters.level} options={vocab.levels} onChange={set("level")} />
          <label>From
            <input type="date" value={filters.date_from} onChange={(e) => set("date_from")(e.target.value)} />
          </label>
          <label>To
            <input type="date" value={filters.date_to} onChange={(e) => set("date_to")(e.target.value)} />
          </label>
          <label className="check">
            <input type="checkbox" checked={filters.upcoming} onChange={(e) => set("upcoming")(e.target.checked)} /> Upcoming only
          </label>
        </div>
        <div className="row">
          <button type="submit" disabled={busy}>{busy ? "Searching" : "Search"}</button>
          <button type="button" className="secondary" onClick={() => { setQuery(""); setFilters(EMPTY); setData(null); }}>Clear</button>
        </div>
      </form>
      {error && <p className="error">{error}</p>}
      {u && (
        <p className="understood">
          <span className="muted">Searching for</span>
          {["entity_type", "domain", "chapter", "level"].filter((f) => u[f]).map((f) => <span className="tag" key={f}>{u[f]}</span>)}
          {u.upcoming && <span className="tag">upcoming</span>}
          {(u.date_from || u.date_to) && (
            <span className="tag">{u.date_from ? fmtDate(u.date_from) : "any date"} to {u.date_to ? fmtDate(u.date_to) : "any date"}</span>
          )}
          {u.semantic_query && u.semantic_query.trim().toLowerCase() !== query.trim().toLowerCase() && <span className="tag quote">“{u.semantic_query}”</span>}
          <span className="small muted">{u.parser === "llm" ? "filters read by the AI" : u.parser === "rules" ? "filters read from your words" : ""}</span>
        </p>
      )}
      {data && data.results.length === 0 && (
        <p className="empty">Nothing matches all of these filters. Remove one filter, or widen the dates.</p>
      )}
      {data?.results.length > 0 && (
        <ol className="results">
          {data.results.map((r) => (
            <li className={`result-row ${r.type}`} key={`${r.type}-${r.id}`}>
              <span className={`badge ${r.type}`}>{TYPE_LABEL[r.type] || r.type}</span>
              <div>
                <h3>{r.url ? <a href={r.url} target="_blank" rel="noreferrer">{r.title}</a> : r.title}</h3>
                <p className="muted small">{r.subtitle}</p>
                <p className="small">{r.snippet}</p>
                {r.why.length > 0 && (
                  <ul className="why" aria-label="Why it matched">{r.why.map((w) => <li key={w}>{w}</li>)}</ul>
                )}
              </div>
              <span className="relevance" title="Similarity to your search">{Math.round(r.relevance * 100)}%</span>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
