---
name: spec-review
description: 'Builds an interactive page to review a local Markdown plan, spec, TDD, ADR or RFC. Use when the user says "review page", "página de revisão", "UI preview of the plan" or "sync what I validated"; Do NOT use for writing or approving the document.'
license: CC-BY-4.0
metadata:
  author: Dávilos Tavares - github.com/davilos
  version: '1.2.1'
---

# Spec Review

The page is a **mirror** of local Markdown, never the source: rebuild it when the `.md` files change, and never edit the generated HTML by hand.

## Profiles

| Profile | What it reads | What the page adds | Read before working on it |
| --- | --- | --- | --- |
| `tlc-spec-lean` | a `plan.md` with `Shape` and `Landing` (older: `Flow` and `Impact`) | Visual / Plan text tabs, Where / Why / Proof cards, doors. **You write the code-derived fields** | [tlc-spec-lean.md](references/tlc-spec-lean.md) |
| `tlc-spec-driven` | a feature folder with `spec.md`, `design.md`, `tasks.md`... (3.x to 5.x) | one tab per file; criteria, slices, tasks and checks reviewed one by one; linked IDs | [tlc-spec-driven.md](references/tlc-spec-driven.md) |
| `generic` | any other Markdown; several files become tabs | nothing | - |

The build detects the profile and keeps it on rebuilds. When the user names a format, pass `--profile`: their word wins. Exit 3 means two profiles fit: ask the user. Wrong detection, or a new profile: [profiles.md](references/profiles.md).

## Pieces

| Piece | Role |
| --- | --- |
| `scripts/extract.py` | shows the profile, tabs and sections |
| `scripts/build_page.py` | builds the HTML; `--mark-published` records link and hash |
| `scripts/check_page.cjs` | proves in jsdom that everything is shown, in order |
| `scripts/sync_review.py` | brings the page's validations into the review state |
| `scripts/build_preview.py` | tlc-spec-lean only, optional: before/after mockups from `ui-preview.json` |
| review state | `.specs/features/{slug}/spec-review.json`, or `{stem}-spec-review.json` beside a document. Written by the scripts; you write only tlc-spec-lean's code-derived fields |

## Procedure

Run from the project root. `{skill-dir}` holds this file; `{target}` is a `.md` file, several, or a feature folder; `{tmp}` is a scratch directory outside the repository.

0. **Sync first** if the review state has an `artifact_url`, **before** anyone changes the documents (validations on old text stop counting), and whenever the user asks:
   1. `ArtifactData` `list` with `url` = `artifact_url`, `collection: "review"`, `out_dir: {tmp}/review-db`.
   2. `python3 {skill-dir}/scripts/sync_review.py {target} --dir {tmp}/review-db`.
   3. Tell the user the summary; for each rejected row, ask what is wrong before touching the documents. Then go on with the steps below to rebuild and republish.
1. **Read.** `python3 {skill-dir}/scripts/extract.py {target} [--profile P]`. If the sections look wrong, the document's headings are the problem: tell the user, do not work around it.
2. **tlc-spec-lean only: write the code-derived fields**, as its reference says. Every `where` is a `file:line` you checked; never invent one.
3. **Build.** `python3 {skill-dir}/scripts/build_page.py {target} --out {tmp}/{name}.html [--profile P] [--lang en|pt]`. Pass `--lang` only when the user asks for the other language. Exit 1: fix your fields if they misstate the plan; report a `coverage: x.md:N` error with its line. Note `STALE` (published page is outdated), `RECHECK` (validated text changed), `AC-CHANGED` / `AC-NEW` / `AC-REMOVED` (criteria the reviewer has not seen) and the images listed.
4. **Check.** `node {skill-dir}/scripts/check_page.cjs {tmp}/{name}.html [path/to/node_modules/jsdom]` must print `"ok": true` with full coverage; do not publish otherwise. If jsdom is missing: `npm install --prefix {tmp}/jsdom jsdom`, then pass `{tmp}/jsdom/node_modules/jsdom`.
5. **Publish.**
   - **New page:** `Artifact` with `icon: "document"` and `capabilities: {"db": {"rules": [{"path": "review", "read": "view", "write": "admin"}]}, "user": {}}` (the validate buttons need them). Then `ArtifactData` `list` of `review` confirms access.
   - **Republish:** `url` = `artifact_url` (read the artifact first if this conversation has not) and omit `capabilities`, so it keeps its own.
   - **Images:** pass each one the build listed in `files`, at the same path (`{"img/x.png": "{tmp}/img/x.png"}`), on the first publish and when it changes.
   - **Afterwards, always:** `python3 {skill-dir}/scripts/build_page.py {target} --mark-published --url {link}` (`--url` only the first time).
   - **No `Artifact` tool:** give the absolute path of the HTML to open in a browser. It has no validate buttons, so ask the user which sections they validate.
6. **Tell the user** the profile, link or path, check result (sections, rows, diagrams, coverage per file), any `RECHECK`, and changed criteria by citation (`P1 AC 1 changed`). For tlc-spec-lean, say that Where / Why / Proof are your reading of the code.
7. **tlc-spec-lean only: offer the UI preview.** `python3 {skill-dir}/scripts/build_preview.py {plan} --detect`; on `ui: yes`, offer it once with its cost (about 20% more tokens), unless the review state has `"ui_preview": false`. Read [ui-preview.md](references/ui-preview.md) before drawing it.

**Validating is not approving.** Never write `**Approved**:`, `**Status**:` or `**Reviewed**:` from the page's validations; only the user or the skill that wrote the document does.

## Read on demand

- [troubleshooting.md](references/troubleshooting.md): a script error or warning, or something odd on the page.
- [examples.md](references/examples.md): full runs per profile, with the result message.
- [validation-and-page-rules.md](references/validation-and-page-rules.md): how buttons, citations, changed criteria, diagrams and fidelity work, when the user asks or before changing the scripts.
