# Examples

Read this when unsure how the steps of SKILL.md chain together for a request, or how to word the result. Step numbers are those of SKILL.md.

**First page for a TDD.** The user says: "quero revisar o docs/tdd-robo.md numa página". Actions: `extract.py docs/tdd-robo.md` (generic) → `build_page.py docs/tdd-robo.md --out {tmp}/tdd-robo.html` → `check_page.cjs` → publish as a new artifact with the db and user capabilities, passing the listed images in `files` → `--mark-published --url {link}`. Result: "Página publicada: {link}. Perfil generic; 20 seções, 113 linhas, 3 diagramas; check ok, cobertura 675/675."

**A tlc-spec-driven feature.** The user says: "faz a página de revisão da feature lembrete-vencimento". Actions: `extract.py .specs/features/lembrete-vencimento` (tlc-spec-driven 5.x: spec, design, review, tasks, verification) → build → check → publish → `--mark-published --url {link}`. Result: "Página publicada: {link}. 5 abas, 40 itens revisáveis (LEMB-01…LEMB-09, S1–S3, C1), 33 links entre IDs; cobertura spec 73/73 · design 81/81 · review 28/28 · tasks 26/26 · verification 23/23."

**A plan after review.** The user says: "updated S2 in the plan, refresh the page". Actions: step 0 (pull the `review` collection, `sync_review.py .specs/features/dunning/plan.md --dir ...`, tell the summary) → build: `RECHECK change:2` → re-read the code, fix the code-derived fields → build, check, republish to the same `url`, `--mark-published`. Result: same link; S2 shows "validated · changed since" until the user validates it again.

**The user names the format.** The user says: "revisa esse plan.md como documento genérico". Actions: `build_page.py .specs/features/x/plan.md --profile generic --out ...`; the build warns that detection points to tlc-spec-lean and goes on with generic. Result: the plan as a plain mirror, with its own state beside it (`plan-spec-review.json`).

**Agent without the Artifact tool.** Steps 1 to 4, then: "Open /abs/path/to/page.html in a browser. The review buttons only exist on a claude.ai artifact; tell me which sections you validate."
