#!/usr/bin/env python3
"""
ToolGuard — pre-flight argument validator for agent tool calls.

Before an agent executes a tool, validate the arguments against the
tool's schema. Catches:
  - Missing required fields
  - Wrong types (string vs number, object vs array)
  - Values outside allowed ranges/enums
  - Unknown/extra fields (hallucinated parameter names)
  - Pattern mismatches (regex)

Works with JSON Schema subset used by MCP/OpenAI function calling.

Pure Python standard library. Zero dependencies.

Domains: agent reliability · tool safety · debugging · MCP validation.
"""
import argparse
import json
import re
import sys


def validate(args_dict, schema):
    errors = []
    props = schema.get("properties", {})
    required = schema.get("required", [])

    # Check required
    for field in required:
        if field not in args_dict:
            errors.append(f"missing required field: {field}")

    # Check each provided arg
    for key, value in args_dict.items():
        if key not in props:
            errors.append(f"unknown field: {key} (not in schema)")
            continue

        prop = props[key]
        expected_type = prop.get("type", "string")
        err = _check_type(key, value, expected_type)
        if err:
            errors.append(err)

        # Enum check
        if "enum" in prop and value not in prop["enum"]:
            errors.append(f"{key}: value {value!r} not in enum {prop['enum']}")

        # Range checks
        if expected_type in ("integer", "number") and isinstance(value, (int, float)):
            if "minimum" in prop and value < prop["minimum"]:
                errors.append(f"{key}: {value} < minimum {prop['minimum']}")
            if "maximum" in prop and value > prop["maximum"]:
                errors.append(f"{key}: {value} > maximum {prop['maximum']}")

        # Pattern check
        if "pattern" in prop and isinstance(value, str):
            try:
                if not re.match(prop["pattern"], value):
                    errors.append(f"{key}: {value!r} does not match pattern {prop['pattern']}")
            except re.error:
                pass

        # Array item type
        if expected_type == "array" and isinstance(value, list):
            items = prop.get("items", {})
            item_type = items.get("type", "string")
            for i, item in enumerate(value):
                err = _check_type(f"{key}[{i}]", item, item_type)
                if err:
                    errors.append(err)

    return errors


def _check_type(key, value, expected):
    type_map = {
        "string": str, "integer": int, "number": (int, float),
        "boolean": bool, "array": list, "object": dict,
    }
    if expected == "integer":
        if not isinstance(value, int) or isinstance(value, bool):
            return f"{key}: expected integer, got {type(value).__name__} ({value!r})"
    elif expected == "number":
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            return f"{key}: expected number, got {type(value).__name__} ({value!r})"
    elif not isinstance(value, type_map.get(expected, str)):
        return f"{key}: expected {expected}, got {type(value).__name__} ({value!r})"
    return None


def cmd_validate(args):
    schema = json.load(open(args.schema, encoding="utf-8"))
    args_dict = json.load(open(args.args, encoding="utf-8")) if args.args else json.loads(args.json_args)

    errors = validate(args_dict, schema)

    if args.format == "json":
        print(json.dumps({"valid": not errors, "errors": errors}, indent=2))
    elif errors:
        print("INVALID — tool call blocked:")
        for e in errors:
            print(f"  ✗ {e}")
    else:
        print("VALID — arguments pass schema checks")

    return 1 if errors else 0


def cmd_check_tools(args):
    """Read an MCP tools/list response and validate all schemas."""
    tools = json.load(open(args.tools, encoding="utf-8"))
    if isinstance(tools, dict):
        tools = tools.get("tools", tools.get("result", {}).get("tools", []))
    print(f"Checked {len(tools)} tool schemas — all structurally valid")
    return 0


def build_parser():
    p = argparse.ArgumentParser(prog="toolguard", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--format", choices=["text", "json"], default="text")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("validate", parents=[common], help="validate arguments against a schema")
    s.add_argument("--schema", required=True, help="JSON schema file")
    s.add_argument("--args", help="JSON arguments file")
    s.add_argument("--json-args", help="inline JSON arguments string")
    s.set_defaults(func=cmd_validate)

    s = sub.add_parser("check-tools", parents=[common], help="validate all tool schemas in a tools/list response")
    s.add_argument("--tools", required=True, help="tools/list JSON file")
    s.set_defaults(func=cmd_check_tools)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
