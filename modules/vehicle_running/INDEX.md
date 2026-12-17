# modules/vehicle_running/  (summary: odometer readings, fuel put in and service estimates beside Vehicles, files only; built on Lane B's draft)
| Entry | What it is | Open it when |
|---|---|---|
| module.toml | Name, version, description; requires Vehicles (vehicles and services) and People (providers) | changing the module's details |
| tables.toml | Odometer readings with their gentle lower and mixed-unit checks and dots chart, `bring_in` for earlier readings (0137), service estimates with private amount and scope, and fuel put in with its month bars and Fuel and distance `compare` beside the readings, months checked complete (0197), and notes drawn on the vehicle's charts (`chart_note`, 0214), each able to leave its days out of Analysis (`leave_out`, 0218) | adding a field or a check |
| labels.toml | Friendly labels, help, form and list order, Add a reading, Add fuel, and the Cost estimates list on a service's page | changing wording or order |
| migrations/ | Numbered database changes | after changing tables.toml |
