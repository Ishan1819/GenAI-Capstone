import hashlib
from collections import Counter


def strip_boilerplate(pages: list[dict], min_share: float = 0.5) -> list[dict]:
    """Remove site chrome (navigation menu, footer) before chunking: lines that appear on at least `min_share` of the
    pages. Left in, this text dominates the chunks and crowds the real answer out of the top-k for general
    questions. The first page (the site root) keeps one copy so that text stays searchable once."""
    if len(pages) < 4:
        return pages
    lines = lambda p: [l for l in (x.strip() for x in p["text"].split("\n")) if l]
    counts = Counter(l for p in pages for l in set(lines(p)))
    repeated = {l for l, c in counts.items() if c / len(pages) >= min_share}
    out = [pages[0]]
    for p in pages[1:]:
        kept = [l for l in lines(p) if l not in repeated]
        if kept:
            out.append({**p, "text": "\n".join(kept)})
    return out


def chunk_text(text: str, size: int = 900, overlap: int = 150) -> list[str]:
    parts = []
    for line in (l.strip() for l in text.split("\n")):
        while len(line) > size:  # very long paragraph: hard split
            parts.append(line[:size])
            line = line[size:]
        if line:
            parts.append(line)

    chunks, cur = [], ""
    for p in parts:
        if cur and len(cur) + len(p) + 1 > size:
            chunks.append(cur)
            tail = cur[-overlap:].split(" ", 1)[-1]  # start overlap on a word boundary
            cur = f"{tail}\n{p}"
        else:
            cur = f"{cur}\n{p}" if cur else p
    if cur:
        chunks.append(cur)
    return chunks


def make_chunks(pages: list[dict]) -> list[dict]:
    out = []
    for page in pages:
        title = page["title"].replace(" | ISDIC", "").strip()
        for i, text in enumerate(chunk_text(page["text"])):
            cid = hashlib.sha1(f"{page['url']}#{i}".encode()).hexdigest()[:16]
            out.append({
                "id": cid,
                # every chunk starts with its page title, so a passage from the middle of the Pune chapter page
                # still says it is about Pune when embedded and when shown to the LLM
                "text": text if text.startswith(f"## {title}") else f"[{title}]\n{text}",
                "metadata": {"url": page["url"], "title": page["title"], "chunk": i, "source": "web"},
            })
    return out
