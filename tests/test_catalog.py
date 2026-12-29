import pytest

from shop.catalog import find_book, list_books


def test_catalog_has_three_books_in_order():
    assert [(book.id, book.amount) for book in list_books()] == [
        ("1", 2300),
        ("2", 2500),
        ("3", 2800),
    ]


def test_find_book_returns_matching_book():
    assert find_book("2").title.startswith("The Making of Prince of Persia")


@pytest.mark.parametrize("book_id", [None, "", "9", " 1"])
def test_find_book_returns_none_for_unknown_id(book_id):
    assert find_book(book_id) is None
