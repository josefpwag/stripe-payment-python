import pytest

from shop.formatting import format_amount


@pytest.mark.parametrize(
    ("amount", "currency", "expected"),
    [
        (2300, "sgd", "S$23.00"),
        (2500, "sgd", "S$25.00"),
        (2800, "sgd", "S$28.00"),
        (5, "sgd", "S$0.05"),
        (0, "sgd", "S$0.00"),
        (123456789, "sgd", "S$1,234,567.89"),
        (2300, "SGD", "S$23.00"),
    ],
)
def test_format_amount(amount, currency, expected):
    assert format_amount(amount, currency) == expected


def test_format_amount_rejects_other_currencies():
    with pytest.raises(ValueError):
        format_amount(2300, "usd")
