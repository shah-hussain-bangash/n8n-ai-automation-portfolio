# Native parser input boundary verification — 30 December 2026

[Hosted run](https://github.com/shah-hussain-bangash/n8n-ai-automation-portfolio/actions/runs/52754347284) · [Permanent evidence](evidence/2026-12-30/n8n-parser-input-boundary-native.json)

**67/67 local regression tests repeated in CI; 30/30 native checks** (one inactive import/export verification of 29 fixture workflows and 29 native n8n 3.7.7 executions), 290 terminal output assertions, 29/29 exact local-output matches. Nine accepted plain-text cases (English, Arabic, Chinese, Russian, bounded multi-item inputs and exact byte/item limits), twenty expected rejections (invalid scope/envelope, binary, over-limit text, duplicate IDs, markup, URL/path delimiters, Unicode control characters, atomic mixed-data rejection). Binary seed used valid fictional base64 data and MIME metadata; guard and expected output unchanged. All temporary state removed, no network connectivity or external dispatch.

18 local cases not repeated natively, listed in the evidence. Some invalid wrapper/empty batch cases cannot be directly emitted as n8n item streams. No inbound transport or authentication test, production parser reachability, exploitability, actual vulnerability remediation or deployment approval. Five HIGH findings remain unresolved; production release NO-GO.
