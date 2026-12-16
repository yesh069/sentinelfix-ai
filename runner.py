import ast
import json
import subprocess
import sys
from pathlib import Path

p = json.load(sys.stdin)
Path(p["path"]).parent.mkdir(exist_ok=True)
Path(p["path"]).write_text(p["code"])
Path(p["testpath"]).write_text(p["tests"])
results = {}


def run(name, args):
    proc = subprocess.run(args, capture_output=True, text=True, timeout=20)
    results[name] = dict(
        ok=proc.returncode == 0,
        status=proc.returncode,
        command=" ".join(args),
        output=(proc.stdout + proc.stderr)[:4000],
    )


run("Tests", ["python", "-m", "pytest", "-q", "--tb=short", p["testpath"]])
run("Bandit", ["bandit", "-q", p["path"]])
nodes = list(ast.walk(ast.parse(p["code"])))
literals = nodes + list(ast.walk(ast.parse(p["tests"])))
hits = [
    n.lineno
    for n in literals
    if isinstance(n, ast.Constant)
    and isinstance(n.value, str)
    and n.value.startswith(("FAKE_", "ghp_", "sk-", "AKIA"))
]
scan = subprocess.run(
    ["detect-secrets", "scan", "--no-verify", "--all-files", p["path"], p["testpath"]],
    capture_output=True,
    text=True,
    timeout=20,
)
findings = json.loads(scan.stdout)["results"] if scan.returncode == 0 else None
results["Credential scan"] = dict(
    ok=findings == {},
    command="detect-secrets scan --no-verify --all-files",
    status=scan.returncode,
    output="Scanner error" if findings is None else f"Files flagged: {len(findings)}",
)
results["Secrets"] = dict(
    ok=not hits, command="AST literal prefix check", output=f"Flagged lines: {hits}"
)
imports = [n for n in nodes if isinstance(n, (ast.Import, ast.ImportFrom))]
names = {a.name for n in imports if isinstance(n, ast.Import) for a in n.names}
names.update(n.module or "" for n in imports if isinstance(n, ast.ImportFrom))
unknown = sorted(str(x) for x in names if x not in sys.stdlib_module_names)
results["Dependencies"] = dict(
    ok=not unknown,
    command="AST standard library allowlist",
    output=f"External imports: {unknown}. CVE feed unavailable offline.",
)
print(json.dumps(results))
