# tests/older_data/  (summary: made-up households saved by earlier versions, as SQL text, for the upgrade tests; decision 0386)
| Entry | What it is | Open it when |
|---|---|---|
| core-13-taylor.sql | The Taylor example as the program of 29 November 2026 saved it (core step 13) | testing an upgrade across most steps |
| core-19-taylor.sql | The Taylor example as the program of 17 December 2026 saved it (core step 19) | testing an upgrade from a test build |
| beta-0.1.0-garcia.sql | The Garcia example as the 0.1.0 beta saved it (core step 31) | testing the upgrade people will make to 2.0 |

Never edit these. Each is `sqlite3`'s own dump of a file made by that version's `tools/load_example.py`.
