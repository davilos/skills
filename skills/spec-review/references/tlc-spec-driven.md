# tlc-spec-driven profile

Read this when the profile is tlc-spec-driven: a feature folder `.specs/features/{slug}/` written by tlc-spec-driven. The page is built only from the files; you write nothing into the review state (`.specs/features/{slug}/spec-review.json`, written by the scripts).

## Tabs

One tab per file, in this order, for the files that exist; an expected file that is missing shows as a switched-off tab with `-`, and fills in once it exists.

| Tab | File | Version | Expected |
| --- | --- | --- | --- |
| spec | `spec.md` | 3.x, 4.x, 5.x | yes |
| context | `context.md` | 3.x, 4.x, 5.x | no |
| design | `design.md` | 3.x, 4.x, 5.x | yes |
| review | `review.md` (the plan read cold before Tasks) | 5.x | no |
| tasks | `tasks.md` | 3.x, 4.x, 5.x | yes |
| verification | `verification.md` (the Verifier's report) | 4.x, 5.x | yes |
| validation | `validation.md` | 3.x | yes |
| screens | `screens.md` | 4.x, 5.x | no |

`proofs.md` stays out: it is the tail of the test runs, written by a script, not text to review. Other `.md` files in the folder (`tasks-p2.md`, an addendum) stay out too; build them as generic pages if the user wants them.

**Version.** The build prints it (`PROFILE tlc-spec-driven 5.x`):

- **3.x** when the Verifier's report is `validation.md` (and there is no `verification.md`);
- **5.x** when `spec.md` has `## Must never`, `## External behavior` or `## Answers`, `tasks.md` has `## Slices` (or `### S1:` slice headings), or `design.md` has `**Reviewed**:`;
- **4.x** when the folder has `verification.md`, or `spec.md` / `tasks.md` carry `**Approved**:`;
- 3.x otherwise.

Criteria that start with their ID do not decide the version: hand-written 3.x and 4.x specs already do that, and they are reviewed the same way.

**Detection** needs `spec.md` (with `User Stories` or `Requirement Traceability`), `design.md` (`Architecture Overview` or `Components`) or `tasks.md` (`Task Breakdown` or `Slices`). A folder with only a Verifier report, or a spec written in another shape (a short bug-fix spec with `Problema` / `Causa raiz`), is not recognized: build its files as generic pages, or pass `--profile tlc-spec-driven` when the user says it is a tlc-spec-driven feature.

## What the user reviews

Besides each section and each table row (`Must never`, `External behavior`, the review's `Findings`...):

| Unit | Where | Cited as |
| --- | --- | --- |
| each criterion of a numbered list under `## User Stories` that starts with its requirement ID (`1. **BILL-01** WHEN ...`, 5.x; also `**DT-01** — WHEN` in older specs) | spec | `BILL-01` |
| each EARS criterion (`WHEN` / `IF` / `WHILE` / `WHERE` / `The system`) of a numbered list under a story `### P1: ...`, without an ID in front | spec | `P1 AC 2` |
| each EARS bullet of `## Edge Cases` (3.x, 4.x; 5.x writes edge cases as criteria under their story) | spec | `Edge Cases #1` |
| each slice of `## Slices` (`- [ ] **S1** <title> - BILL-01, BILL-02`, 5.x) or slice heading `### S1: ...` | tasks | `S1` |
| each task heading `### T1: ...` (the fingerprint covers the task's whole body; 3.x, 4.x) | tasks | `T1` |
| each check paragraph `**C1** - ...` in `## Checks` (4.x; optional in 5.x) | tasks | `C1` |
| the same check paragraphs in a `## Checks` at the end of `spec.md`, where 4.x puts them when Tasks is skipped | spec | `C1` |

One list can mix criteria with and without an ID: each item takes the first form that fits it. Only an ID alone counts: in `**L-001 preservada:** WHEN ...` the bold holds more than the ID, so the item is not read as `L-001`.

When a citation would repeat on the page (two stories both `P1`), it falls back to `Section #N`; a citation repeated across tabs gets the tab in front (`spec · Risks #2`). The number button on the page copies exactly what the user should cite, and `sync_review.py` reports rejected units the same way.

**Changed criteria** are the units with `"ac": true`: the criteria with or without an ID and the Edge Cases bullets.

## Links across tabs

IDs the files define become links wherever the text writes them:

| ID | Defined by |
| --- | --- |
| `BILL-01` | the criterion that starts with it; in older specs without that, the first cell of a `Requirement Traceability` row |
| `S1` | a slice in `## Slices`, or a `### S1:` heading |
| `T1` | a task heading |
| `C1` | a check, in `tasks.md` or `spec.md` |
| `N1` | the first cell of a spec `## Must never` row (design.md's `## Must never` rows link back to it) |
| `R1` | the first cell of a review.md `## Findings` row |
| `P1` | a story heading |

An ID defined twice on the page gets no link (it would point to the wrong one); a requirement written both as a criterion and in a Requirement Traceability row links to the criterion. Under each requirement ID the page lists the slices, tasks and checks whose text cites it ("cited by S1 C1"); a range a slice closes (`BILL-04..06`, `BILL-04–06`, `BILL-04 to BILL-06`) cites every ID in it. Nothing else is inferred: an ID the files never write is never linked, and a requirement no slice, task or check cites shows no list.

## Approval

tlc-spec-driven writes `**Approved**:` (4.x, 5.x) or `**Status**:` in the files, and 5.x `**Reviewed**:` in design.md; the page shows these lines as text. Validating on the page is not approving: never write any of them from the badges.
