from examples.conversion import conversion_rate


def test_normal():
    assert conversion_rate(8, 2) == 4.0


def test_regression():
    assert conversion_rate(8, 0) == 0
