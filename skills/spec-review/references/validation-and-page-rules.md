# Validation and page rules

Read this when the user asks how the page works or why something shows as it does, when interpreting `RECHECK`, `AC-*` or validation keys, or before changing the template or the scripts.

## Validating on the page

Every section with content has "Validate" / "Undo", and every reviewable row has "Confirm" / "Reject" (pressing the lit one again takes it back to pending). Only people who can edit the artifact see the buttons.

- **Storage.** A click writes to the artifact db at `review/{key}` (`contexto`, `row:riscos:2`, `spec-user-stories`...) as `{state, fp, doc, by, at}`, where `fp` is the fingerprint of the text the user saw. When the text changes later, the page shows "validated · changed since" on its own.
- **Rows are reviewed one by one.** Table rows are numbered per section; a profile adds its own units (an EARS criterion, a slice, a task, a check, a one-way door). A click on the number copies what to cite (`Riscos #2`, `BILL-02`, `P1 AC 2`, `S1`); when the user cites it in the conversation, `extract.py` shows where it is.
- **Sections and rows.** The section's "Validate" also confirms all its rows, and "Undo" takes them back to pending. A section counts as validated only when it and all its rows are.
- **Empty sections are not validated.** A section with no content, or whose whole content is `None - <why>` (also `N/A`, `-`, `Nenhum`, `Nada`, `Não se aplica`), shows "nothing to validate" and stays out of the progress count.

## Changed criteria

For tlc-spec-lean and tlc-spec-driven. The review state keeps `ac_baseline`: each acceptance criterion as the reviewer last saw it (a tlc-spec-lean slice's numbered criteria; a tlc-spec-driven spec's criteria, the profile's `items` with `"ac": true`). Criteria are paired by content, so renumbering alone flags nothing.

- **What shows.** `AC-CHANGED`: "criterion changed" with "See before" (a word diff). `AC-NEW`: "new criterion". `AC-REMOVED`: struck through at the end of its slice or section. A notice at the top lists them all.
- **What clears a flag.** It stays across any number of republishes until the reviewer acknowledges it: confirming or rejecting the criterion on its current text (tlc-spec-driven), or validating its slice or section on its current text. Removed criteria also clear with "Seen" (`review/gone:<slice or section>`), the only way when their slice or section is gone.
- **When the baseline moves.** `--mark-published` and `sync_review.py` move it forward only for what was acknowledged. The first publish (no baseline yet) flags nothing.
- Other units (table rows, slices, tasks, checks, doors) keep only "changed since".

## Fidelity guarantees

- **Complete and in order.** The build fails if any piece of any file is missing from the page data; the check fails if a piece does not appear inside its section, in its tab and in document order. Nothing is summarized, reordered or added.
- **Literal text.** Markdown the page does not render (HTML, footnotes, reference links, setext headings) raises a build warning and shows as raw text, without losing content. A link to a heading jumps to it; a link to a local file stays as text.
- **Nothing invented.** Links between IDs exist only for IDs the files define; "cited by" lists only units whose text writes the ID. In tlc-spec-lean, what comes from reading the code is labeled as such on the page.
- **Version.** The page shows the hash of each file and the build time. `--mark-published` keeps the fingerprint of the text the user validated and never recomputes it, so what changed becomes "changed since" on the page and `RECHECK` in the terminal until it is validated again.
- **When changing the scripts:** the coverage scripts mirror the template's Markdown, so change both together.

## Page rules

- **Tabs.** Several files become one tab each, with its own title, path and hash. A missing expected file is a switched-off tab.
- **Diagrams.** Every mermaid block is drawn by Mermaid 11.17.2 from `cdn.jsdelivr.net` (allowed in Artifacts), with its source folded under it and a "Copy source" button; the expand icon opens it full screen (zoom, drag). Offline, or when a block does not parse, the source stays open with the reason.
- **Step by step.** A label that starts with a number (`1. dispara`) and a message numbered by `autonumber` are steps: a click lights the step and repeats it under the drawing, and two or more add Previous / Next (← → in full screen). A drawing with no numbers has no stepper; numbers are never invented.
- **Interface language.** Buttons and labels follow the page language (`pt` or `en`); section names, row text and the documents' own words are never translated.

## Older state files

`review-page.json` (from plan-review) and `{stem}-doc-review.json` (from doc-review) are renamed on first use; the artifact link and validations carry over.
