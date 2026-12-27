# modules/comms/  (summary: Comms: who to reach if phones are down, radios, tests, channels, call signs and a radio log; decision 0403)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; requires People, Household stock is optional (places) | changing the module's details |
| tables.toml | Who to reach and how, radios and devices with Mark tested and a test-due reminder, tests done, channels and frequencies, call signs with a renew-by reminder, and a radio log kept on this computer | adding a field or a list |
| labels.toml | Household words and help, form and list order, what sits under More details | changing wording or what a first form shows |
| sheets.toml | Comms plan sheet: who to reach, channels and radios in use; no call signs, log or notes | changing what prints |
| migrations/ | Numbered database changes | after changing tables.toml |
