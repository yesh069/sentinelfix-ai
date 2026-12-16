"""Compile bounded standalone functions into independently tested repairs."""

import ast
import keyword
import re
from difflib import unified_diff
from pathlib import Path

import groq_client

SIGNALS = {
    "ratio": "ZeroDivisionError",
    "mean": "ZeroDivisionError",
    "first": "IndexError",
    "last": "IndexError",
}
CAUSE = {
    "ratio": "zero denominator",
    "mean": "empty average",
    "first": "empty sequence at first element",
    "last": "empty sequence at last element",
}
FORMS = {"ratio": "a / b", "mean": "sum(a) / len(a)", "first": "a[0]", "last": "a[-1]"}
EXAMPLES = {"conversion": "examples/conversion.py", "recent": "examples/recent.py"}


def identifier(s):
    return (
        bool(re.fullmatch(r"[a-z][a-z0-9_]{0,29}", s))
        and not keyword.iskeyword(s)
        and s not in ("sum", "len", "pytest")
        and not s.startswith(("gsk_", "ghp_", "sk_"))
    )


def substitute(expr, args):
    return re.sub(r"\b[ab]\b", lambda m: args[0 if m[0] == "a" else 1], expr)


def parse(path, source, trace):
    if (
        not re.fullmatch(r"(?:[a-z][a-z0-9_]{0,29}/)?[a-z][a-z0-9_]{0,29}\.py", path)
        or len(source) > 1000
    ):
        raise ValueError()
    if not all(identifier(x) for x in path[:-3].split("/")) or not source.isascii():
        raise ValueError()
    tree = ast.parse(source)
    if len(tree.body) != 1 or not isinstance(tree.body[0], ast.FunctionDef):
        raise ValueError()
    fn = tree.body[0]
    args = [a.arg for a in fn.args.args]
    if (
        not all(identifier(n) for n in [fn.name, *args])
        or len(set(args)) != len(args)
        or len(args) not in (1, 2)
    ):
        raise ValueError()
    for shape, expression in FORMS.items():
        if len(args) != (2 if shape == "ratio" else 1):
            continue
        expr = substitute(expression, args)
        canonical = f"def {fn.name}({', '.join(args)}):\n    return {expr}\n"
        if ast.dump(tree) == ast.dump(ast.parse(canonical)):
            break
    else:
        raise ValueError()
    if source.replace("\r\n", "\n") not in (canonical, canonical.rstrip()):
        raise ValueError()
    if not re.search(
        r'(?:^|[/\s"])' + re.escape(path) + r'(?::2\b|", line 2\b)', trace
    ) or not re.search(r"\b" + SIGNALS[shape] + r"\b", trace):
        raise ValueError()
    return dict(
        path=path, before=canonical, shape=shape, name=fn.name, args=args, expr=expr
    )


def example(key):
    path = EXAMPLES[key]
    return parse(
        path,
        Path(path).read_text(encoding="utf8"),
        f"{path}:2 " + ("IndexError" if key == "recent" else "ZeroDivisionError"),
    )


def investigate(d):
    f = d["function"]
    shape = f["shape"]
    result = groq_client.choose(
        d,
        "diagnosis",
        {
            "exception": SIGNALS[shape],
            "expression": FORMS[shape],
            "line": 2,
            "task": "Identify the cause and boundary input.",
        },
        {"cause": list(CAUSE.values()), "boundary": ["empty list", "zero divisor"]},
    )
    verified = bool(
        result
        and result["cause"] == CAUSE[shape]
        and result["boundary"] == ("zero divisor" if shape == "ratio" else "empty list")
    )
    if result and not verified:
        d["inference"][-1]["status"] = "rejected evidence mismatch"
    return dict(
        path=f["path"],
        before=f["before"],
        source=f["before"].splitlines()[1],
        line=2,
        reason=f"{f['name']} evaluates {f['expr']} with a {CAUSE[shape]}. The requested boundary result is zero.",
        confidence="Groq diagnosis corroborated by AST and trace"
        if verified
        else "AST and trace match · deterministic",
    )


def options(shape):
    condition = "b != 0" if shape == "ratio" else "a"
    inverse = "b == 0" if shape == "ratio" else "not a"
    return [
        f"return {FORMS[shape]} if {condition} else 0",
        f"return 0 if {inverse} else {FORMS[shape]}",
    ]


def plan(d):
    shape = d["function"]["shape"]
    if "plan" in d:
        return dict(d["plan"], style=1 - d["plan"]["style"])
    context = {
        "expression": FORMS[shape],
        "cause": CAUSE[shape],
        "contract": "Return 0 on the failing boundary. Preserve all normal results.",
    }
    repair = groq_client.choose(d, "repair", context, {"replacement": options(shape)})
    tests = groq_client.choose(
        d,
        "regression",
        {
            **context,
            "task": "Select distinct numeric inputs for a normal case and verify the boundary.",
        },
        {
            "first": ["3", "7", "9", "11"],
            "second": ["2", "4", "6"],
            "boundary": ["zero divisor", "empty list"],
        },
    )
    if tests and tests["boundary"] != (
        "zero divisor" if shape == "ratio" else "empty list"
    ):
        d["inference"][-1]["status"] = "rejected evidence mismatch"
        tests = None
    return dict(
        style=options(shape).index(repair["replacement"]) if repair else 0,
        x=int(tests["first"]) if tests else 8,
        y=int(tests["second"]) if tests else 2,
    )


def build(f, plan):
    shape = f["shape"]
    if parse(f["path"], f["before"], f["path"] + ":2 " + SIGNALS[shape]) != f:
        raise ValueError()
    x, y, style = plan["x"], plan["y"], plan["style"]
    if (
        not all(type(i) is int and 1 <= i <= 99 for i in (x, y))
        or type(style) is not int
        or style not in (0, 1)
    ):
        raise ValueError()
    replacement = substitute(options(shape)[style], f["args"])
    before = f["before"]
    after = before.splitlines()[0] + "\n    " + replacement + "\n"
    path = f["path"]
    name = f["name"]
    module = path[:-3].replace("/", ".")
    testpath = "test_sf_" + path[:-3].replace("/", "_") + ".py"
    normal = f"{x}, {y}" if shape == "ratio" else f"[{x}, {y}]"
    boundary = f"{x}, 0" if shape == "ratio" else "[]"
    expected = {"ratio": x / y, "mean": (x + y) / 2, "first": x, "last": y}[shape]
    tests = f"from {module} import {name}\n\n\ndef test_normal():\n    assert {name}({normal}) == {expected!r}\n\n\ndef test_regression():\n    assert {name}({boundary}) == 0\n"
    diff = "".join(
        unified_diff(before.splitlines(True), after.splitlines(True), path, path)
    )
    diff += "".join(unified_diff([], tests.splitlines(True), "/dev/null", testpath))
    return dict(
        path=path,
        before=before,
        after=after,
        tests=tests,
        testpath=testpath,
        diff=diff,
        line=2,
        source=before.splitlines()[1],
        reason=f"Guard {CAUSE[shape]} in {name}. Return zero at the specified boundary and preserve the original calculation otherwise.",
    )
