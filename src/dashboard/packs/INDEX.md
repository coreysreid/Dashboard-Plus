# src/dashboard/packs/  (summary: country packs: national emergency numbers, bodies and water amounts, each sourced and dated)
Read by `core/country_packs.py` (decision 0193) and `core/pack_layers.py` (0363). State and council layers go in `states/` and `councils/` folders here (none shipped until each item has a checked official source; decision 0385 says what is waiting). A layer no person has read through says `status = "Draft: check before relying on it"`. These files are national level only; a test keeps state and regional names out.

| Entry | What it is | Open it when |
|---|---|---|
| australia.toml | Australia: one national body and the local-authority question (no number or water amount yet) | changing the Australian pack |
| new_zealand.toml | New Zealand: 111, national bodies, 3 litres a day, the local-authority question | changing the New Zealand pack |
| united_kingdom.toml | United Kingdom: 999 and 112, a national body, 3 litres a day, the local-authority question | changing the UK pack |
| united_states.toml | United States: 911, two federal bodies, 1 US gallon a day, the local-authority question | changing the US pack |
