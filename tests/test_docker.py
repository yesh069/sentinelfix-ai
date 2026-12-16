import pytest

from cases import cases, proposal
from sandbox import passed, validate


@pytest.mark.parametrize("key", cases)
def test_docker(key):
    result = validate(proposal(key))
    assert passed(result), result
    result["after"]["Tests"]["ok"] = False
    assert not passed(result)
    del result["after"]["Tests"]
    assert not passed(result)
