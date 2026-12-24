#!/usr/bin/env python3
"""Builds the discovery canvas (one HTML file) from a tlc-discover design document.

  build.py .design/<name>.md --outline
      what the canvas must cover, line by line, and the IDs of the canvas that already exists
  build.py .design/<name>.md --data canvas.json [--spike FILE ...] [--out FILE]
      checks the data against its sources and writes .design/<name>.html

Run from the project root. Payloads and the document's own diagrams are copied from the cited
lines, never from the data file. Exit 1 lists every problem and writes nothing.
"""
import argparse
import base64
import hashlib
import html
import json
import re
import sys
from datetime import datetime
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
# data key -> ID prefix, heading on the page
KINDS = {
    "spikes": ("SPK", "Achados de spikes"),
    "criteria": ("CA", "Critérios de aceite"),
    "entities": ("ENT", "Entidades afetadas"),
    "interfaces": ("IF", "Interfaces e telas"),
    "integrations": ("INT", "Integrações"),
    "decisions": ("ADR", "Decisões"),
    "events": ("EV", "Eventos"),
    "open": ("AB", "Em aberto"),
}
OPEN_KINDS = {"question": "pergunta", "contract": "contrato", "permission": "permissão", "flag": "flag",
              "risk": "risco", "rfc": "RFC", "spike": "spike", "design": "design"}
ORIGIN = {"design": "documento", "spike": "spike", "repo": "repositório"}
COMMON = {"id", "title", "text", "src", "refs"}
EXTRA = {"spikes": {"examples"}, "entities": {"fields"}, "interfaces": {"examples", "kind"},
         "integrations": {"examples"}, "decisions": {"examples"}, "events": {"examples"},
         "open": {"kind", "before", "default", "looked"}}
LOOSE = {"overview": {"title", "text", "src"}, "glossary": {"term", "text", "src"},
         "diagrams": {"title", "text", "src", "code", "refs"},
         "states": {"title", "src", "refs", "states", "transitions"},
         "relations": {"from", "to", "card", "label", "src"}}
IMAGES = {".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg", ".webp": "webp", ".gif": "gif"}
MAX_SPAN = 30
ID_RE = re.compile(r"\b(?:CA|SPK|ENT|IF|INT|ADR|EV|AB)-\d{2}\b")
CARD_RE = re.compile(r"(\|o|\|\||\}o|\}\|)(--|\.\.)(o\||\|\||o\{|\|\{)")
SECRETS = re.compile(r"Bearer\s+[\w.~+/-]{12,}|Basic\s+[A-Za-z0-9+/]{16,}|eyJ[\w-]{8,}\.[\w-]{8,}|\b(?:sk|rk|pk)[-_][\w-]{16,}"
                     r"|\bgh[pousr]_\w{20,}|\bAKIA[0-9A-Z]{16}\b|-----BEGIN [A-Z ]*PRIVATE KEY")
PERSONAL = re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b|\b[\w.+-]+@(?!example\.)[\w-]+\.[\w.]+\b")
# Identifiers a diagram drawn by the agent may carry: paths, snake_case, camelCase, PascalCase.
CODE_LIKE = re.compile(r"(?<![\w<])/\w[\w/{}.-]*|\b\w+_\w+\b|\b[a-z]+[A-Z]\w*\b|\b[A-Z][a-z]+[A-Z]\w*\b")
PLAIN_NAME = re.compile(r"(?<![\w<])/\w[\w/{}:.-]*|\b[a-z0-9]+_\w+\b")
MERMAID_WORDS = {"sequenceDiagram", "stateDiagram", "erDiagram", "classDiagram", "classDef", "linkStyle"}

errors, warnings = [], []
esc = html.escape


# ---------- the design document ----------

def fences(lines):
    """Fenced blocks as (first, last, language), 1-based and including the fence lines."""
    out, start, mark, lang = [], None, "", ""
    for n, line in enumerate(lines, 1):
        m = re.match(r"\s*(`{3,}|~{3,})\s*([\w-]*)", line)
        if not m:
            continue
        if start is None:
            start, mark, lang = n, m[1], m[2].lower()
        elif m[1].startswith(mark) and not m[2]:
            out.append((start, n, lang))
            start = None
    return out


def cells(line):
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def requirements(lines):
    """What the canvas must cite: (first line, last line, allowed prefixes, what it is, column names)."""
    blocks = fences(lines)
    fenced = {n for a, b, _ in blocks for n in range(a, b + 1)}
    need = [(a, b, ("diagram",), "mermaid diagram", None) for a, b, lang in blocks if lang == "mermaid"]
    section, sub, work, open_by_slice, in_open = "", "", [], set(), False
    n = 0
    while n < len(lines):
        n += 1
        line = lines[n - 1]
        if n in fenced:
            continue
        head = re.match(r"(#{1,6})\s+(.*)", line)
        if head:
            title = head[2].strip().strip("`")
            if len(head[1]) <= 2:
                section, sub = title.lower(), ""
            elif len(head[1]) == 3:
                sub = title
        status = re.match(r">\s*Status:\s*(.*)", line)
        if status and not re.match(r"(confirmed|declined|superseded)", status[1], re.I):
            need.append((n, n, ("AB",), "verdict not confirmed", None))
        # open questions: the list after "Open, default taken" (or an open-questions heading), and RFC / Spike / Design lines
        lead = re.sub(r"^[\W_]+", "", line).lower()
        item = re.match(r"\s{0,3}(?:\d+[.)]|[-*])\s+\S", line)
        if re.match(r"(open, defaults? taken|open questions?\b|perguntas? (em aberto|abertas?)|quest(ões|oes) (em aberto|abertas)|em aberto\b)", lead):
            in_open = True
        elif in_open and line.strip() and not item and not line.startswith("  "):
            in_open = False
        elif in_open and item:
            need.append((n, n, ("AB",), "open question", None))
            open_by_slice.add(sub)
        if not in_open and re.match(r"\s*[-*]\s+\**(RFC|Spike|Design)\b\**\s*:", line):
            need.append((n, n, ("AB",), "RFC, spike or design pending", None))
            open_by_slice.add(sub)
        if section == "key decisions" and re.match(r"\d+[.)]\s", line):
            need.append((n, n, ("ADR",), "key decision", None))
        if re.match(r"\s*[-*]?\s*`(GET|POST|PUT|PATCH|DELETE|HEAD) ", line):
            need.append((n, n, ("IF", "INT"), "endpoint", None))
        # tables: State -> criteria, Column -> entity, Slice -> status of the work
        if line.lstrip().startswith("|") and n < len(lines) and re.fullmatch(r"\s*\|?[\s:|-]*-[\s:|-]*", lines[n]):
            first, header, n, rows = n, [c.lower() for c in cells(line)], n + 1, []
            while n < len(lines) and lines[n].lstrip().startswith("|"):
                n += 1
                rows.append((n, cells(lines[n - 1])))
            if header[0] in ("state", "estado"):
                need += [(r, r, ("CA",), "state: " + c[0], None) for r, c in rows]
            elif header[0] in ("column", "coluna"):
                need.append((first, n, ("ENT",), "table schema", [c[0].strip("`* ") for _, c in rows]))
            elif header[0] == "slice":
                work += [(r, re.sub(r"\[(.*?)\]\(.*?\)", r"\1", c[0]).strip("`* "), c[-1]) for r, c in rows]
    for r, name, status in work:
        if not status.strip("`* ").lower().startswith("clear") and name not in open_by_slice:
            need.append((r, r, ("AB",), "slice not clear: " + name, None))
    return sorted(need, key=lambda x: x[:2])


# ---------- sources ----------

class Sources:
    def __init__(self, design, spikes):
        self.root, self.design = Path.cwd().resolve(), design.resolve()
        self.spikes = {Path(s).resolve() for s in spikes}
        self.used, self.cache = set(), {}

    def lines(self, path):
        if path not in self.cache:
            self.cache[path] = path.read_text(encoding="utf-8", errors="replace").splitlines()
        return self.cache[path]

    def resolve(self, src, where):
        """'design:12-20', 'path:12' or 'image.png' -> dict, or None after recording the error."""
        m = re.fullmatch(r"(.+?):(\d+)(?:-(\d+))?", src) if isinstance(src, str) else None
        name = m[1] if m else str(src)
        path = self.design if name == "design" else (self.root / name).resolve()
        origin = "design" if path == self.design else "spike" if path in self.spikes else "repo"
        if not path.is_file():
            return errors.append(f"{where}: source {src!r} does not exist")
        if origin == "repo" and self.root not in path.parents:
            return errors.append(f"{where}: {src!r} is outside the project; pass it with --spike if it is one")
        if path.suffix.lower() == ".html" and path == self.design.with_suffix(".html"):
            return errors.append(f"{where}: the canvas cannot be its own source")
        self.used.add(path)
        shown = path.relative_to(self.root).as_posix() if self.root in path.parents else path.name
        if path.suffix.lower() in IMAGES:
            return {"image": path, "origin": origin, "label": shown, "text": "", "a": 0, "b": -1}
        if not m:
            return errors.append(f"{where}: {src!r} needs a line, as in {name}:12 or {name}:12-20")
        a, b = int(m[2]), int(m[3] or m[2])
        if not 1 <= a <= b <= len(self.lines(path)):
            return errors.append(f"{where}: {src!r} is out of range ({len(self.lines(path))} lines)")
        return {"origin": origin, "label": f"{shown}:{src[len(name) + 1:]}", "a": a, "b": b,
                "text": "\n".join(self.lines(path)[a - 1:b]), "suffix": path.suffix.lower().lstrip(".")}


def present(token, text):
    flat = lambda s: re.sub(r"\s+", " ", s).strip()
    return re.search(r"(?<!\w)" + re.escape(flat(token)) + r"(?!\w)", flat(text)) is not None


def redact(text, keys, where):
    for key in keys:
        k = re.escape(key)
        value = r"""(?P<v>"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[^\s"'{\[][^,}\n]*)"""
        # a header line hides everything to its end; elsewhere only the value goes
        text, n1 = re.subn(rf"(?im)^([ \t<>]*{k}[ \t]*:[ \t]*)[^\n]+$", r"\1[REDACTED]", text)
        text, n2 = re.subn(rf"""(?i)(["']?(?<!\w){k}(?!\w)["']?\s*[:=]\s*)(?!\[REDACTED\]){value}""", r'\1"[REDACTED]"', text)
        if not n1 + n2:
            errors.append(f"{where}: redact {key!r} matched no value (an object or list is not redacted: name its keys)")
    return text


# ---------- checks ----------

def check(data, sources, need):
    ids, cites = {}, []  # cites: (prefix, item, src dict)

    def shape(obj, allowed, where):
        if not isinstance(obj, dict):
            errors.append(f"{where}: expected an object")
            return False
        for k in sorted(set(obj) - allowed):
            errors.append(f"{where}: unknown key {k!r}")
        return True

    def evidence(obj, prefix, where, optional=False):
        for k in ("src", "refs", "examples", "fields", "states", "transitions"):
            if not isinstance(obj.get(k, []), list):
                errors.append(f"{where}: {k} must be a list")
                obj[k] = []
        found = [s for s in (sources.resolve(x, where) for x in obj.get("src", [])) if s]
        if not obj.get("src") and not optional:
            errors.append(f"{where}: no src. What has no source goes to `open`")
        for s in found:
            if s["b"] - s["a"] >= MAX_SPAN:
                errors.append(f"{where}: {s['label']} spans more than {MAX_SPAN} lines; cite the lines that say it")
        obj["_src"] = found
        cites.extend((prefix, obj, s) for s in found)
        for i, ex in enumerate(obj.get("examples", []), 1):
            w = f"{where} example {i}"
            if not shape(ex, {"title", "src", "lang", "redact"}, w) or not ex.get("src"):
                errors.append(f"{w}: needs a src")
                continue
            s = ex["_s"] = sources.resolve(ex["src"], w)
            if s:
                s["text"] = redact(s["text"], ex.get("redact", []), w)
                found = found + [s]
                cites.append((prefix, obj, s))
        return "\n".join(s["text"] for s in found)

    def named(tokens, proof, where):
        for t in tokens:
            if not present(t, proof):
                errors.append(f"{where}: `{t}` is not in the cited lines. Cite where it is, or move it to `open`")

    def ticks(*texts):
        """What a text names: everything in backticks, and paths and snake_case names outside them."""
        return [t for x in texts for t in re.findall(r"`([^`]+)`", x or "")
                + [w.rstrip(".") for w in PLAIN_NAME.findall(re.sub(r"`[^`]+`", " ", x or ""))]]

    if not shape(data, {"title", *KINDS, *LOOSE}, "data"):
        return ids
    for key in [*KINDS, *LOOSE]:
        if not isinstance(data.setdefault(key, []), list):
            errors.append(f"{key}: expected a list")
            data[key] = []

    for key, (prefix, _) in KINDS.items():
        for i, it in enumerate(data[key], 1):
            where = f"{key}[{i}]"
            if not shape(it, COMMON | EXTRA.get(key, set()), where):
                continue
            iid = str(it.get("id", ""))
            where = iid or where
            if not re.fullmatch(prefix + r"-\d{2}", iid):
                errors.append(f"{where}: id must look like {prefix}-01")
            elif iid in ids:
                errors.append(f"{where}: id used twice")
            ids[iid] = it
            if not it.get("title"):
                errors.append(f"{where}: no title")
            looked = key == "open" and it.get("looked")
            proof = evidence(it, prefix, where, optional=looked)
            if looked:
                proof += "\n" + "\n".join(sources.lines(sources.design))
            named(ticks(it.get("title"), it.get("text"), it.get("default")), proof, where)
            if key == "entities":
                named([str(it.get("title", "")).strip("`")], proof, where)
                for f in it.get("fields", []):
                    if shape(f, {"name", "type", "null", "key", "ref", "note"}, where + " field"):
                        named([f.get("name", "?"), *(f[k] for k in ("type", "ref") if f.get(k)), *ticks(f.get("note"))], proof, where)
            if key == "open":
                if it.get("kind") not in OPEN_KINDS:
                    errors.append(f"{where}: kind must be one of {', '.join(OPEN_KINDS)}")
                if it.get("before") not in ("issues", "plan"):
                    errors.append(f"{where}: before must be issues or plan")
    # screens carry no payload; any other interface or integration shows a real one or has its gap in `open`
    gaps = {r for ab in data["open"] if isinstance(ab, dict) for r in ab.get("refs", [])}
    for it in data["interfaces"] + data["integrations"]:
        if isinstance(it, dict) and it.get("kind") != "screen" and not it.get("examples") and it.get("id") not in gaps:
            errors.append(f"{it.get('id')}: no example and no open item with it in refs")

    for key, allowed in LOOSE.items():
        for i, it in enumerate(data[key], 1):
            where = f"{key}[{i}]"
            if not shape(it, allowed, where):
                continue
            proof = evidence(it, "diagram" if key == "diagrams" else key, where)
            named(ticks(it.get("title"), it.get("text"), it.get("term"), it.get("label")), proof, where)
            if key == "diagrams":
                block = next((b for b in need if b[2] == ("diagram",) for s in it["_src"]
                              if s["origin"] == "design" and s["a"] <= b[1] and s["b"] >= b[0]), None)
                it["_own"] = not it.get("code")
                if it["_own"] and not block:
                    errors.append(f"{where}: no code, and src does not point at a mermaid block of the design")
                elif it["_own"]:
                    it["code"] = "\n".join(sources.lines(sources.design)[block[0]:block[1] - 1])
                else:
                    named(sorted(set(CODE_LIKE.findall(it["code"])) - MERMAID_WORDS), proof, where)
            if key == "states":
                names = [s.get("name") for s in it.get("states", [])]
                named([n or "?" for n in names], proof, where)
                for s in it.get("states", []):
                    shape(s, {"name", "initial", "final"}, where)
                for t in it.get("transitions", []):
                    if shape(t, {"from", "to", "on"}, where):
                        named(ticks(t.get("on")), proof, where)
                        for end in ("from", "to"):
                            if t.get(end) not in names:
                                errors.append(f"{where}: transition {end} {t.get(end)!r} is not one of its states")
            if key == "relations":
                if not CARD_RE.fullmatch(str(it.get("card", ""))):
                    errors.append(f"{where}: card must be a Mermaid cardinality such as ||--o{{")
                for end in ("from", "to"):
                    if not str(it.get(end)).startswith("ENT-") or it.get(end) not in ids:
                        errors.append(f"{where}: {end} must be the ID of an entity")
    if not data["overview"]:
        errors.append("overview: empty; it needs at least the problem")

    for owner, refs in [(k, v.get("refs", [])) for k, v in ids.items()] + \
                       [(f"{k}[{i}]", v.get("refs", [])) for k in ("diagrams", "states") for i, v in enumerate(data[k], 1) if isinstance(v, dict)]:
        errors.extend(f"{owner}: refs {r!r}, which does not exist" for r in refs if r not in ids)

    # coverage: everything the design states has an item of the right kind, one each
    for a, b, prefixes, what, columns in need:
        hits = [it for p, it, s in cites if p in prefixes and s["origin"] == "design" and s["a"] <= b and s["b"] >= a
                and (p != "diagram" or it.get("_own"))]
        if not hits:
            errors.append(f"design:{a}: {what}: no {' or '.join(prefixes)} cites it")
        elif columns:
            have = {f.get("name") for it in hits for f in it.get("fields", [])}
            errors.extend(f"design:{a}: column {c!r} is missing from {hits[0].get('id')}" for c in columns if c not in have)
    for prefix in ("CA", "ADR", "AB"):
        for it in ids.values():
            lines = {a for a, _, ps, _, _ in need if prefix in ps for p, o, s in cites
                     if p == prefix and o is it and s["origin"] == "design" and s["a"] <= a <= s["b"]}
            if len(lines) > 1:
                errors.append(f"{it.get('id')}: covers design lines {sorted(lines)}; write one {prefix} for each")
    for s in sorted(sources.spikes - sources.used):
        errors.append(f"spike {s.name}: nothing cites it")
    return ids


# ---------- page ----------

def inline(text, ids):
    def prose(t):
        t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", esc(t))
        return ID_RE.sub(lambda m: link(m[0]) if m[0] in ids else m[0], t)
    parts = re.split(r"`([^`]+)`", text or "")
    return "".join(f"<code>{esc(p)}</code>" if i % 2 else prose(p) for i, p in enumerate(parts))


def link(iid):
    return f'<a class="id" href="#{iid}">{iid}</a>'


def para(text, ids):
    return "".join(f"<p>{inline(p, ids)}</p>" for p in (text or "").split("\n") if p.strip())


def srcs(it):
    return '<p class="src">' + " ".join(f'<span data-origin="{s["origin"]}">{esc(s["label"])}</span>' for s in it.get("_src", [])) + "</p>" if it.get("_src") else ""


def mermaid(code):
    return (f'<div class="mmd"><div class="draw" hidden></div><p class="note" hidden></p>'
            f'<details open><summary>Código do diagrama</summary><pre class="mermaid">{esc(code)}</pre></details></div>')


def example(ex):
    s = ex["_s"]
    head = f'<figcaption><b>{esc(ex.get("title") or "Exemplo")}</b><span class="origin" data-origin="{s["origin"]}">{ORIGIN[s["origin"]]}</span><span class="path">{esc(s["label"])}</span>'
    if "image" in s:
        kind = IMAGES[s["image"].suffix.lower()]
        body = f'<img alt="{esc(ex.get("title") or s["label"])}" src="data:image/{kind};base64,{base64.b64encode(s["image"].read_bytes()).decode()}">'
        return f'<figure class="ex">{head}</figcaption>{body}</figure>'
    return f'<figure class="ex">{head}<button type="button" class="copy">Copiar</button></figcaption><pre><code>{esc(s["text"])}</code></pre></figure>'


def card(it, ids, cited, extra="", tags=""):
    iid = it["id"]
    refs = "".join(link(r) for r in it.get("refs", []))
    back = "".join(link(r) for r in cited.get(iid, []) if r not in it.get("refs", []))
    rel = (f'<span>Relacionado {refs}</span>' if refs else "") + (f'<span>Citado por {back}</span>' if back else "")
    return (f'<article class="item" id="{iid}"><button type="button" class="id copy-id" title="Copiar o ID">{iid}</button><div class="body">'
            f'<h3>{inline(it["title"], ids)}{tags}</h3>{para(it.get("text"), ids)}{extra}'
            + "".join(example(e) for e in it.get("examples", []))
            + (f'<p class="rel">{rel}</p>' if rel else "") + srcs(it) + "</div></article>")


def fields_table(it, ids):
    if not it.get("fields"):
        return ""
    rows = "".join(f'<tr><td><code>{esc(f["name"])}</code>{" <small>" + esc(f["key"]) + "</small>" if f.get("key") else ""}</td><td>{esc(f.get("type", ""))}</td>'
                   f'<td>{esc(f.get("null", ""))}</td><td>{"<code>" + esc(f["ref"]) + "</code>" if f.get("ref") else ""}</td><td>{inline(f.get("note"), ids)}</td></tr>' for f in it["fields"])
    return f'<div class="scroll"><table><tr><th>Campo</th><th>Tipo</th><th>Nulo</th><th>Referência</th><th>Nota</th></tr>{rows}</table></div>'


def erd(data, ids):
    name = lambda e: '"' + e["title"].replace("`", "").replace('"', "'") + '"'
    word = lambda t: re.sub(r"\W+", "_", t).strip("_") or "x"
    out = ["erDiagram"]
    for e in data["entities"]:
        out.append(f"  {name(e)}" + (" {" if e.get("fields") else ""))
        for f in e.get("fields", []):
            key = f.get("key", "") if re.fullmatch(r"(PK|FK|UK)(, ?(PK|FK|UK))*", f.get("key", "")) else ""
            out.append(f'    {word(f.get("type") or "tipo_em_aberto")} {word(f["name"])} {key}'.rstrip())
        if e.get("fields"):
            out.append("  }")
    for r in data["relations"]:
        out.append(f'  {name(ids[r["from"]])} {r["card"]} {name(ids[r["to"]])} : "{(r.get("label") or "").replace("`", "").replace(chr(34), chr(39))}"')
    return "\n".join(out)


def machine(m):
    # ":" and ";" end a label in a state diagram
    safe = lambda t: (t or "").replace("`", "").replace(":", "\u2236").replace(";", ",")
    num = {s["name"]: f"s{i}" for i, s in enumerate(m["states"])}
    out = ["stateDiagram-v2", "  direction LR"] + [f"  {num[s['name']]} : {safe(s['name'])}" for s in m["states"]]
    out += [f"  [*] --> {num[s['name']]}" for s in m["states"] if s.get("initial")]
    out += [f"  {num[t['from']]} --> {num[t['to']]}" + (f" : {safe(t['on'])}" if t.get("on") else "") for t in m.get("transitions", [])]
    out += [f"  {num[s['name']]} --> [*]" for s in m["states"] if s.get("final")]
    return "\n".join(out)


def render(data, ids, status, meta):
    cited = {}
    for k, it in ids.items():
        for r in it.get("refs", []):
            cited.setdefault(r, []).append(k)
    section = lambda title, body, empty: f'<section><h2>{title}</h2>{body or f"<p class=empty>{empty}</p>"}</section>'

    def items(key, empty, extra=lambda it: "", tags=lambda it: ""):
        return section(KINDS[key][1], "".join(card(it, ids, cited, extra(it), tags(it)) for it in data[key]), empty)

    def drawing(d, code, note):
        refs = "".join(link(r) for r in d.get("refs", []))
        return (f'<article class="item wide"><h3>{inline(d.get("title"), ids)}<span class="tag">{note}</span></h3>{para(d.get("text"), ids)}{mermaid(code)}'
                + (f'<p class="rel"><span>Relacionado {refs}</span></p>' if refs else "") + srcs(d) + "</article>")

    def diagrams(want_erd):
        return "".join(drawing(d, d["code"], "do documento" if d["_own"] else "desenhado a partir das fontes") for d in data["diagrams"]
                       if bool(re.match(r"\s*(erDiagram|classDiagram)", d["code"])) == want_erd)

    count = len(data["open"])
    issues = [it for it in data["open"] if it["before"] == "issues"]
    alert = (f'<p class="alert"><a href="#tab-aberto"><b>{count}</b> {"ponto" if count == 1 else "pontos"} em aberto</a>, {len(issues)} a fechar antes de abrir issues.</p>'
             if count else '<p class="alert ok">Nenhum ponto em aberto.</p>')
    overview = "".join(f'<article class="lead"><h3>{inline(o.get("title"), ids)}</h3>{para(o.get("text"), ids)}{srcs(o)}</article>' for o in data["overview"])
    er = diagrams(True)
    if data["entities"] and (data["relations"] or not er):
        er += f'<article class="item wide"><h3>Entidades e relações<span class="tag">gerado dos campos abaixo</span></h3>{mermaid(erd(data, ids))}</article>'
    gloss = "".join(f'<div class="term"><dt>{inline(g.get("term"), ids)}</dt><dd>{para(g.get("text"), ids)}{srcs(g)}</dd></div>' for g in data["glossary"])

    def open_extra(it):
        return (f'<p class="default"><b>Default assumido:</b> {inline(it["default"], ids)}</p>' if it.get("default") else "") + \
               (f'<p class="default"><b>Procurado em:</b> {esc(it["looked"])}</p>' if it.get("looked") else "")

    def open_group(title, group):
        return section(title, "".join(card(it, ids, cited, open_extra(it), f'<span class="tag warn">{OPEN_KINDS[it["kind"]]}</span>') for it in group), "Nada nesta etapa.")

    no_example = lambda it: "" if it.get("examples") or it.get("kind") == "screen" else '<p class="empty">Sem exemplo real: ver Em Aberto.</p>'
    tabs = [
        ("visao", "Visão Geral & Spikes", f'<p class="status"><b>Veredito</b> {inline(status, ids) if status else "O documento não traz a linha de Status."}</p>{alert}<div class="leads">{overview}</div>'
         + (items("spikes", "") if data["spikes"] else "") + items("criteria", "O documento não define estados ou critérios.")),
        ("fluxos", "Fluxos & Estados", section("Fluxos", diagrams(False), "O documento não traz fluxo.")
         + section("Máquina de estados", "".join(drawing(m, machine(m), "gerado dos estados citados") for m in data["states"]), "Nenhuma máquina de estados além dos diagramas acima.")),
        ("contratos", "ERD & Contratos", section("ERD", er, "Nenhuma entidade afetada.") + items("entities", "Nenhuma entidade afetada.", lambda it: fields_table(it, ids))
         + items("interfaces", "Nenhuma interface no documento.", no_example, lambda it: f'<span class="tag">{esc(it["kind"])}</span>' if it.get("kind") else "")
         + items("integrations", "Nenhuma integração no documento.", no_example)),
        ("adrs", "ADRs & Linguagem", items("decisions", "Nenhuma decisão fechada no documento.")
         + section("Linguagem ubíqua", f"<dl>{gloss}</dl>" if gloss else "", "Nenhum termo definido nas fontes.") + items("events", "Nenhum evento nas fontes.")),
        ("aberto", "Em Aberto", open_group("Fechar antes de abrir issues", issues) + open_group("Fechar antes do Plan", [it for it in data["open"] if it["before"] == "plan"])),
    ]
    nav = "".join(f'<a role="tab" id="tab-{k}" href="#tab-{k}" aria-controls="p-{k}">{esc(t)}{f"<span class=count>{count}</span>" if k == "aberto" else ""}</a>' for k, t, _ in tabs)
    panels = "".join(f'<div role="tabpanel" class="panel" id="p-{k}" aria-labelledby="tab-{k}"><h2 class="print-title">{esc(t)}</h2>{b}</div>' for k, t, b in tabs)
    state = json.dumps({"hash": meta["hash"], "ids": {k: v["title"] for k, v in ids.items()}}, ensure_ascii=False).replace("<", "\\u003c")
    fill = {"TITLE": esc(data.get("title") or meta["name"]), "META": esc(f'{meta["path"]} · {meta["hash"]} · gerado em {meta["at"]}'), "TABS": nav, "PANELS": panels, "STATE": state}
    return re.sub(r"\{\{(\w+)\}\}", lambda m: fill[m[1]], (ASSETS / "template.html").read_text(encoding="utf-8"))


def previous(path):
    """State of the canvas already on disk: {} when there is none, None when the file is not a canvas."""
    if not path.exists():
        return {}
    m = re.search(r'<script type="application/json" id="canvas-state">(.*?)</script>', path.read_text(encoding="utf-8", errors="replace"), re.S)
    return json.loads(m[1]) if m else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("design", type=Path)
    ap.add_argument("--outline", action="store_true")
    ap.add_argument("--data", type=Path)
    ap.add_argument("--spike", action="append", default=[], metavar="FILE")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    if not a.design.is_file() or a.design.suffix != ".md":
        ap.error(f"{a.design} is not a Markdown file")
    if a.design.name in ("plan.md", "spec.md", "tasks.md"):
        ap.error(f"{a.design.name} belongs to planning: use spec-review")
    out = a.out or a.design.with_suffix(".html")
    raw = a.design.read_bytes()
    lines = raw.decode("utf-8").splitlines()
    digest, need, old = hashlib.sha256(raw).hexdigest()[:10], requirements(lines), previous(out)
    if old is None:
        sys.exit(f"ERROR {out} exists and is not a canvas; pass another --out")

    if a.outline or not a.data:
        for first, last, prefixes, what, _ in need:
            print(f"design:{first}{f'-{last}' if last > first else ''}\t{' or '.join(prefixes)}\t{what}")
        if old:
            print(f"\n{out}: {'up to date' if old['hash'] == digest else 'STALE, the design changed'}. Keep these IDs:")
            for k, v in old["ids"].items():
                print(f"{k}\t{v}")
        return

    missing = [s for s in a.spike if not Path(s).is_file()]
    if missing:
        sys.exit("ERROR spike not found: " + ", ".join(missing))
    try:
        data = json.loads(a.data.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        sys.exit(f"ERROR {a.data}: {e}")
    ids = check(data, Sources(a.design, a.spike), need)
    if not errors:
        status = next((m[1] for m in (re.match(r">\s*Status:\s*(.*)", x) for x in lines) if m), "")
        root = Path.cwd().resolve()
        shown = a.design.resolve().relative_to(root).as_posix() if root in a.design.resolve().parents else a.design.name
        page = render(data, ids, status, {"name": a.design.stem, "path": shown, "hash": digest, "at": datetime.now().strftime("%d/%m/%Y %H:%M")})
        content = re.sub(r"data:image/[^\"]+", "", page[page.index("<main>"):page.index("</main>")])
        for m in {m[0] for m in SECRETS.finditer(html.unescape(content))}:
            errors.append(f"the page would show a credential ({m[:10]}...): add its key to the example's `redact`")
        for m in sorted({m[0] for m in PERSONAL.finditer(html.unescape(content))}):
            warnings.append(f"personal data on the page: {m}. Redact it unless it is fictitious")
        for k, title in old.get("ids", {}).items():
            if k not in ids:
                warnings.append(f"{k} ({title}) is no longer on the canvas")
            elif ids[k]["title"] != title:
                warnings.append(f"{k} was {title!r}, now {ids[k]['title']!r}: same item?")
    for w in warnings:
        print("WARN", w)
    if errors:
        print("\n".join("ERROR " + e for e in errors), file=sys.stderr)
        sys.exit(1)
    out.write_text(page, encoding="utf-8")
    counts = ", ".join(f"{len(data[k])} {p}" for k, (p, _) in KINDS.items() if data[k])
    print(f"OK {out} ({counts}; {len(need)}/{len(need)} design points covered)")


if __name__ == "__main__":
    main()
