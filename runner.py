import ast
import json
import sys
import subprocess
from pathlib import Path

p = json.load(sys.stdin)
Path("fixtures").mkdir()
Path(p["path"]).write_text(p["code"])
Path(p["testpath"]).write_text(p["tests"])
results = {}


def run(name, args):
    proc = subprocess.run(args, capture_output=True, text=True, timeout=20)
    results[name] = dict(
        ok=proc.returncode == 0,
        command=" ".join(args),
        output=(proc.stdout + proc.stderr)[:4000],
    )


run("Tests", ["python", "-m", "pytest", "-q", "--tb=short", p["testpath"]])
run("Bandit", ["bandit", "-q", p["path"]])
nodes = list(ast.walk(ast.parse(p["code"])))
hits = [
    n.lineno
    for n in nodes
    if isinstance(n, ast.Constant)
    and isinstance(n.value, str)
    and n.value.startswith(("FAKE_", "ghp_", "sk-", "AKIA"))
]
results["Secrets"] = dict(
    ok=not hits, command="AST literal prefix check", output=f"Flagged lines: {hits}"
)
imports = [n for n in nodes if isinstance(n, (ast.Import, ast.ImportFrom))]
names = {a.name for n in imports if isinstance(n, ast.Import) for a in n.names}
names.update(n.module for n in imports if isinstance(n, ast.ImportFrom))
unknown = sorted(str(x) for x in names if x not in sys.stdlib_module_names)
results["Dependencies"] = dict(
    ok=not unknown,
    command="AST standard library allowlist",
    output=f"External imports: {unknown}. CVE feed unavailable offline.",
)
print(json.dumps(results))
