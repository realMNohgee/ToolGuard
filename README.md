# ToolGuard ✅
![CI](https://github.com/realMNohgee/toolguard/actions/workflows/ci.yml/badge.svg) ![Python](https://img.shields.io/badge/python-3.9%2B-blue.svg) ![License](https://img.shields.io/badge/license-MIT-blue.svg)

**Pre-flight argument validator for agent tool calls.** Validates arguments against JSON Schema before execution. Catches missing fields, wrong types, out-of-range values, and hallucinated parameters.

> Part of the **Agentic Reliability Suite**.

## Install
```bash
git clone git@github.com:realMNohgee/toolguard.git
cd toolguard
python3 toolguard.py --help
```

## Quick start
```bash
python3 toolguard.py validate --schema tool_schema.json --args agent_args.json
```

## License
MIT — see [LICENSE](LICENSE).

🧰 **[Tool on Hermtica Marketplace](https://hermtica.com/marketplace)**
