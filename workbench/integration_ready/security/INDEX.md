# Security and privacy handoff

| File | Use |
|---|---|
| [HANDOFF.md](HANDOFF.md) | Ranked current gaps, exact implementation points, acceptance checks, and closed findings. |
| [patches/](patches/) | Applyable Money import redaction patch, checks and remaining privacy gates. |
| [test_security_handoff.py](test_security_handoff.py) | "Synthetic, expected-failure probes for the two live Money import gaps." |

Run the probes from the repository root with `PYTHONPATH=src python -m unittest discover -s workbench/integration_ready/security -p 'test_security_handoff.py' -v`. The three expected failures become passing tests when Lane A lands the fixes and removes their `@expectedFailure` markers.
