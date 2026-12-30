# Parser input protection and static exposure assessment — 30 December 2026

[Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52753473181) · [Permanent evidence](evidence/2026-12-30/n8n-parser-input-boundary.json)

**67/67 local and hosted checks**: 47 input fixture cases (423 assertions) and 20 inventory regression cases. The inactive manual workflow rejects malformed envelopes, binary attachments, markup and disallowed URL/path delimiters, excess UTF-8 bytes, unsupported control characters and duplicate IDs; valid English, Arabic, Chinese and Russian plain text is projected in a bounded batch. It does not invoke a parser or dispatch data. It is not general-purpose sanitization or a pre-decoding transport boundary.

| Inventory | Result |
|---|---:|
| JSON files inspected | 140 |
| Known validation summary files | 24 |
| Actual workflow exports | 78 |
| Nodes | 791 |
| Exports with one or more review flags | 76 |
| Explicit parser node flags | 1 |
| Possible external content flags | 182 |
| External or unclassified trigger flags | 29 |
| Opaque execution/AI flags | 208 |
| Unknown/custom node flags | 2 |

Flags overlap; heuristic counts are not confirmed runtime reachability. First hosted attempt failed because workflow validation summary records held numeric node counts; second run treated unknown shapes as review-required; final run explicitly distinguishes known validation summaries, and no uninspectable shapes remain. No workflows activated or production configuration changed. Five HIGH findings remain unresolved. Native n8n execution, upstream patching, authenticated ingress, transport limits, and live exposure review remain pending. Production remains NO-GO.
