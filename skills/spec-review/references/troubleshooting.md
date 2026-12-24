# Troubleshooting

Read this when a script prints an error or warning you cannot act on, or when the user reports something odd on the page.

- **Exit 3, `ambiguous: tlc-spec-lean (...); tlc-spec-driven (...)`**: the folder has both a tlc-spec-lean plan and tlc-spec-driven files. Ask the user which one and pass `--profile`.
- **`no profile recognizes the folder ...`**: point at the files themselves (generic, one tab each), or pass `--profile tlc-spec-driven` if the user says it is one.
- **`ERROR coverage: x.md:N did not reach the page data`**: the extractor did not parse that line (often an unusual list or table shape). Report it with the line; do not rewrite the document to get around it unless the user wants to.
- **`WARN x.md:N uses HTML / footnote / reference link / setext heading`**: the page shows that text raw. Suggest the plain Markdown form if it matters.
- **`WARN x.md:N shows img/x.png, which does not exist beside the document`** (or outside its folder, or a remote URL): the page shows only the image's name. Fix the path, or tell the user.
- **One section holds the whole document**: the document has only a `#` title and `###` headings, or skips levels. Tell the user to fix the heading levels.
- **Page note `This diagram did not render, so its source is shown: Parse error...`**: the mermaid block has a syntax error. The page is right; tell the user with the error.
- **Page note `The drawings need Mermaid, which did not load`**: the page opened without network or something blocked `cdn.jsdelivr.net`.
- **A row the user cites does not match** (`Riscos #2` is about something else): the documents changed since the page was published and rows renumbered. Rebuild and republish.
- **Validate buttons do not appear**: the artifact was published without the `db` and `user` capabilities, or the viewer cannot edit it. Republish with the capabilities from step 5 of SKILL.md.
- **check: `jsdom not found`**: install it outside the repository as in step 4 of SKILL.md and pass the path.
- **tlc-spec-lean build errors** (`... is not in the plan`, `where has prose`, `door N is cited, but the Landing has 0 door(s)`...): see [tlc-spec-lean.md](tlc-spec-lean.md#troubleshooting-this-profile).
