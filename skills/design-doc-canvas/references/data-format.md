# Data format

One JSON object. Every list is optional except `overview`; unknown keys are errors. Leave out what the sources do not have: the page says it is absent.

## Sources (`src`)

A list of citations, relative to the project root:

- `design:12` or `design:12-20`: lines of the design document;
- `src/invoice.py:4-9`: lines of a repository file;
- `spikes/webhook.http:1-8`: lines of a spike. A file outside the project works only when passed with `--spike`, and every `--spike` file must be cited.

Cite the lines that say it, 30 at most (examples have no limit). Every name in the item must be in them: whatever is in backticks, paths, `snake_case`, fields, types, states and the title of an entity. If proof is in two places, cite both.

## Items

Common keys: `id`, `title`, `src`, and optionally `text` and `refs` (IDs of related items). Text takes backticks, `**bold**`, line breaks as paragraphs, and IDs, which become links. IDs are a prefix and two digits. If the project numbers its own ADRs, keep that number in the title.

| Key | ID | Extra keys | Rule |
| --- | --- | --- | --- |
| `spikes` | `SPK-01` | `examples` | what was found, not what was tried |
| `criteria` | `CA-01` | - | one per row of a slice's state table |
| `entities` | `ENT-01` | `fields` | every column of a schema table; for existing entities, the fields that matter |
| `interfaces` | `IF-01` | `kind`, `examples` | `kind`: `endpoint`, `screen`, `command`... |
| `integrations` | `INT-01` | `examples` | exchange with another system |
| `decisions` | `ADR-01` | `examples` | one per Key decision; only closed ones |
| `events` | `EV-01` | `examples` | domain events named in a source |
| `open` | `AB-01` | `kind`, `before`, `default`, `looked` | one per open question, RFC, spike or design line, plus the gaps you found |

- `fields`: `{"name", "type", "null", "key", "ref", "note"}`; only `name` is required. Omit a type no source gives. `key` is `PK`, `FK`, `UK` or `"FK, UK"`.
- `open.kind`: `question`, `contract`, `permission`, `flag`, `risk`, `rfc`, `spike` or `design`. `before`: `issues` (blocks opening issues) or `plan` (the plan can still close it). `default`: the default the document took. A gap has no line to cite: replace `src` with `looked`, saying where you searched.
- An interface (except `"kind": "screen"`) or integration without `examples` needs an `open` item with its ID in `refs`.

## Examples (`examples`)

`{"title", "src", "redact"}`, where `src` is **one** citation (a string). The script copies the lines; you never write the payload. An image (`.png`, `.jpg`, `.webp`, `.gif`) is cited with no line and embedded; the script cannot read it, so check it for credentials and personal data yourself.

`redact` lists keys whose value becomes `[REDACTED]`, in JSON or in a header: `["Authorization", "cpf"]`. Name the leaf keys, not the object around them.

The contract line of the design document is a valid example when nothing real exists yet; the page labels each example with its origin (documento, repositório, spike).

## Without ID

- `overview`: `{"title", "text", "src"}`. The problem, the direction, what success is; three or four at most. The verdict comes from the `Status:` line by itself.
- `glossary`: `{"term", "text", "src"}`. Only terms a source defines.
- `diagrams`: `{"title", "src", "text", "refs"}`. For a diagram of the document, point `src` at the mermaid block and it is copied. To draw an impact or sequence view the document lacks, add `code` with the Mermaid source and cite where each part comes from; the page labels it as drawn from the sources. ER diagrams go to the contracts tab.
- `states`: `{"title", "src", "refs", "states", "transitions"}`, drawn by the script. States: `{"name", "initial", "final"}`. Transitions: `{"from", "to", "on"}`. Include only transitions a source states; skip it when the document already has the states diagram.
- `relations`: `{"from", "to", "card", "label", "src"}` between `ENT` IDs, with Mermaid cardinality (`||--o{`). The ERD is generated from them and the fields.

## Example (abridged: a real one covers every line of the outline)

```json
{
  "title": "Pagar fatura com Pix",
  "overview": [{"title": "Problema", "text": "O financeiro baixa 40 pagamentos por dia à mão.", "src": ["design:13"]}],
  "spikes": [{"id": "SPK-01", "title": "O webhook traz `end_to_end_id`", "src": ["spikes/webhook.http:7"], "refs": ["INT-01"]}],
  "criteria": [{"id": "CA-01", "title": "Webhook repetido não muda nada", "src": ["design:53"], "refs": ["INT-01"]}],
  "diagrams": [{"title": "Confirmação do Pix", "src": ["design:57-69"], "refs": ["INT-01"]}],
  "states": [{"title": "Status do pagamento", "src": ["design:47"], "refs": ["ENT-01"],
    "states": [{"name": "pending", "initial": true}, {"name": "confirmed", "final": true}],
    "transitions": [{"from": "pending", "to": "confirmed", "on": "webhook"}]}],
  "entities": [{"id": "ENT-01", "title": "payments", "src": ["design:41-47"],
    "fields": [{"name": "status", "type": "text", "null": "no", "note": "`pending`, `confirmed`"}]}],
  "integrations": [{"id": "INT-01", "title": "`POST /webhooks/pix`", "src": ["design:55"],
    "examples": [{"title": "Webhook capturado", "src": "spikes/webhook.http:1-8", "redact": ["Authorization", "payer_document"]}]}],
  "decisions": [{"id": "ADR-01", "title": "O webhook é a única fonte da confirmação", "src": ["design:22"]}],
  "open": [
    {"id": "AB-01", "title": "Quanto tempo o QR vale?", "kind": "question", "before": "plan", "default": "24 horas", "src": ["design:72"]},
    {"id": "AB-02", "title": "Erro do webhook com assinatura inválida", "kind": "contract", "before": "issues", "looked": "documento e spikes/webhook.http", "refs": ["INT-01"]}
  ]
}
```
