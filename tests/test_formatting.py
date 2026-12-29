import pytest

from shop.formatting import format_amount


@pytest.mark.parametrize(
    ("amount", "currency", "expected"),
    [
        (2300, "sgd", "$23.00"),
        (2500, "sgd", "$25.00"),
        (2800, "sgd", "$28.00"),
        (5, "sgd", "$0.05"),
        (0, "sgd", "$0.00"),
        (123456789, "sgd", "$1,234,567.89"),
        (2300, "SGD", "$23.00"),
    ],
)
def test_format_amount(amount, currency, expected):
    assert format_amount(amount, currency) == expected


def test_format_amount_rejects_other_currencies():
    with pytest.raises(ValueError):
        format_amount(2300, "usd")
