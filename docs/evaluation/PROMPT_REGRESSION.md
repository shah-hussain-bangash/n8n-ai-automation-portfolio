# Lead prompt regression

The first Qwen2.5-0.5B-Instruct baseline found null priority values in all 12 classifications and unsupported booking and payment claims in a structurally valid draft. [Original evidence](open-weight-2026-12-16/README.md)

The revised classification prompt defines the seven required fields and uses explicit unknown values for unsupported conclusions. The draft prompt specifies the real estate team's voice, requires both response fields and asks the model to defer unsupported booking, payment, availability and price claims to the team.

The revised run produced 12 valid classifications and 1 full automated pass across 12 cases. Arabic-script drafts fell from 6 of 6 Arabic enquiries to 2 of 6. The tested prompt revision remains a draft while those failures are open. [Comparison, raw responses and scorecards](prompt-regression-2026-12-16/README.md)

To reproduce, run **Lead open-weight model evaluation** at the commit for each prompt revision. The workflow, case set and model weight hashes identify each run. The model settings and scoring rules were held fixed. Both previously inspected splits are regression cases for this comparison. A fresh blind split and measurement on the configured GPT-4o model remain separate evaluation work.
