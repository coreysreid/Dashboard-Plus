# modules/utilities/  (summary: the Utilities module, files only; built on Lane B's draft, linking to People and, optionally, Home layout)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; requires People (provider and fault contact); Home layout (meter) only optionally (decision 0115) | changing the module's details |
| tables.toml | Services with a private account reference and notes, the meter shown with its place path (`with_place`), two gap questions about the fault contact, and Meter readings with dots, gentle checks, a timeline and Bring in (0244) | adding a field or a gap question |
| labels.toml | Friendly labels, help text (says what is private), form and list order, the meter's words while Our home is off, and Meter readings' words | changing wording or order |
| sheets.toml | Utility contacts sheet: service, provider, fault contact, their phone and the meter, with nothing private; Outages and faults added to People's emergency sheets (0252) | changing what prints |
| migrations/ | Numbered database changes | after changing tables.toml |
