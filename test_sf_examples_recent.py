from examples.recent import most_recent


def test_normal():
    assert most_recent([3, 2]) == 2


def test_regression():
    assert most_recent([]) == 0
