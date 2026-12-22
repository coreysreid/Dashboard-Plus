# modules/pet_treatment_plan/  (summary: Pet treatment plan, files only; optional planned times for a pet's treatments)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; requires People and Pets | changing the module's details |
| tables.toml | Pet treatment times (a private health log with `daily` and a Treatment calendar), Pet treatment plans (the `plan` section, window per plan) and Pet planned times marked; as private as the medicine ones (decision 0347) | adding a field or changing what the calendar reads |
| labels.toml | Friendly labels and help text (copy it from the pack or the vet's note; the app never advises), form and list order | changing wording or order |
| migrations/ | Numbered database changes | after changing tables.toml |
