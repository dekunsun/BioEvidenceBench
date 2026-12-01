# Sealed test outputs

- File: `sealed/test_outputs.jsonl.gz`
- SHA-256: `e99118d866ebbf2c1eec1089ee6a5b9c329c990a06d2bd667591ce45b5d3b1f2`
- Responses: 16 (test pages only)
- Sealed at: 2026-12-01T06:48:50+00:00

Do not open this file before the gold labels for every test page are final.
Unseal with `python src/unseal.py 20261201-ocria_claude-opus-5-5_test_G1 --labeller <name>`; it checks the
gold file first and verifies this hash.
