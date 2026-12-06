"""Static AST safety gate for parametric build.py scripts."""
import ast
import pathlib
import sys

ALLOWED_MODULES = {"bpy", "bmesh", "mathutils", "math", "random", "kit"}
FORBIDDEN_CALLS = {
    "eval", "exec", "compile", "__import__", "open", "input",
    "getattr", "setattr", "delattr", "globals", "locals", "vars", "dir", "breakpoint",
}


def check_source(source: str) -> list[str]:
    tree = ast.parse(source)
    errors: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                top = alias.name.split(".", 1)[0]
                if top not in ALLOWED_MODULES:
                    errors.append(f"disallowed import: {alias.name}")
        elif isinstance(node, ast.ImportFrom):
            top = (node.module or "").split(".", 1)[0]
            if top not in ALLOWED_MODULES:
                errors.append(f"disallowed import-from: {node.module}")
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in FORBIDDEN_CALLS:
            errors.append(f"disallowed call: {node.func.id}")
        elif isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            errors.append(f"disallowed dunder attribute: {node.attr}")
    return errors


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python3 tools/desk-check/ast-check.py <build.py>")
    errs = check_source(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    if errs:
        for e in errs:
            print("AST_ERROR:", e)
        raise SystemExit(1)
    print("AST_OK")
