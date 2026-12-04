# Site capabilities draft

A loadable optional module for layered household and remote-site planning. Invented examples only; no safety certification.

| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Module identity and dependencies | loading or promoting the draft |
| tables.toml | Capability, scenario, resource, dependency, resupply and follow-up records | reviewing the model |
| labels.toml | Forms, lists and plain household words | reviewing everyday use |
| sheets.toml | Offline planning summary with no private details | reviewing print |
| migrations/ | Generated SQL for this draft | promoting it |
| example.toml | Invented example site and linked records | loading the draft |
| SCENARIOS.md | Layered screen and record walks | reviewing the household flow |
| ACCEPTANCE.md | Exact promotion checks and refusal paths | implementing core support |
| NOTES.md | Decisions, tradeoffs, source boundaries and core gaps | deciding what to build |
| reference.py | “Calculate a proposed water estimate and dependency trace without claiming site safety.” | reviewing proposed core logic |
| test_reference.py | “Test the proposed water and dependency reference without touching shipped core.” | checking proposed logic |
