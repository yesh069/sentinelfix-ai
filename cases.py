import ast
from difflib import unified_diff
from pathlib import Path

# Only bundled examples may supply executable text.
cases = {
    "config": (
        "Verbose error details enabled",
        "Medium",
        "CWE-209",
        "ConfigurationAlert config.py:2",
        "show_details enables diagnostics in all environments. Restrict details to development.",
        '    return environment == "development"',
        """from service import show_details


def test_normal():
    assert show_details("development")


def test_regression():
    assert not show_details("production")
""",
    ),
    "catalog": (
        "Unsafe product search query",
        "Critical",
        "CWE-89",
        "DatabaseError GET /products/search catalog.py:2",
        "search interpolates the product name into SQL. Bind the name separately.",
        """    return db.execute("SELECT id FROM products WHERE name = ?", (name,)).fetchall()""",
        """import sqlite3
from service import search


def lookup(name):
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE products(id INTEGER, name TEXT)")
    db.execute("INSERT INTO products VALUES (1, ?)", (name,))
    return search(db, name)


def test_normal():
    assert lookup("Tea") == [(1,)]


def test_regression():
    assert lookup("Chef's tea") == [(1,)]
""",
    ),
    "orders": (
        "Order ownership check missing",
        "High",
        "CWE-862",
        "AccessPolicyError GET /orders orders.py:2",
        "visible returns the order ID without comparing owners. Deny other users.",
        '    return order["id"] if order["owner"] == user else None',
        """from service import visible

order = {"id": 1, "owner": 3}


def test_normal():
    assert visible(order, 3) == 1


def test_regression():
    assert visible(order, 4) is None
""",
    ),
    "billing": (
        "Embedded billing credential",
        "High",
        "CWE-798",
        "SecretAlert billing.py:5",
        "credential returns a literal. Read BILLING_KEY from the environment. Revoke and rotate any exposed key and review history.",
        '    return os.environ["BILLING_KEY"]',
        """import pytest
from service import credential


def test_normal(monkeypatch):
    monkeypatch.setenv("BILLING_KEY", "fixture")
    assert isinstance(credential(), str)


def test_regression(monkeypatch):
    monkeypatch.delenv("BILLING_KEY", raising=False)
    with pytest.raises(KeyError):
        credential()
""",
    ),
    "cart": (
        "Empty cart calculation fails",
        "Medium",
        "",
        "ZeroDivisionError GET /cart cart.py:2",
        "average divides by the item count even for empty carts. Return zero for an empty list.",
        "    return sum(prices) / len(prices) if prices else 0",
        """from service import average


def test_normal():
    assert average([2, 4]) == 3


def test_regression():
    assert average([]) == 0
""",
    ),
}


def proposal(key):
    _, _, _, log, reason, fix, tests = cases[key]
    path = f"fixtures/{key}.py"
    before = Path(path).read_text()
    function = ast.parse(before).body[-1]
    if not isinstance(function, ast.FunctionDef):
        raise ValueError("Fixture shape mismatch")
    line = function.body[0].lineno
    if not log.endswith(f"{key}.py:{line}"):
        raise ValueError("Source mismatch")
    rows = before.splitlines()
    source = rows[line - 1]
    rows[line - 1] = fix
    after = "\n".join(rows) + "\n"
    ast.parse(after)
    ast.parse(tests)
    testpath = f"fixtures/test_{key}.py"
    test = tests.replace("from service import", f"from fixtures.{key} import")
    diff = "".join(
        unified_diff(before.splitlines(True), after.splitlines(True), path, path)
    )
    diff += "".join(unified_diff([], test.splitlines(True), "/dev/null", testpath))
    return dict(
        path=path,
        line=line,
        source=source,
        reason=reason,
        before=before,
        after=after,
        tests=test,
        testpath=testpath,
        diff=diff,
    )
