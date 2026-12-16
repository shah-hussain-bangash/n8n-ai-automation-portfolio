# Lead prompt regression

The first Qwen2.5-0.5B-Instruct baseline found null priority values in all 12 classifications and an unverified booking and payment claim in a structurally valid draft. [Original evidence](open-weight-2026-12-16/README.md)

The revised classification prompt defines the seven required fields and uses explicit unknown values for unsupported conclusions. The draft prompt specifies the voice of the real estate team, requires both response fields and asks the model to defer unsupported booking, payment, availability and price claims to the team.

Run the same prompts on the same Qwen weights and llama.cpp runtime through **Lead open-weight model evaluation**. The workflow, case set and model weight hashes identify each run. The model settings and scoring rules are held fixed. Both previously inspected splits are regression cases for this comparison. A fresh blind split and measurement on the configured GPT-4o model remain separate evaluation work.
