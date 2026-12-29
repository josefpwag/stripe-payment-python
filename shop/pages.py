from flask import Blueprint, render_template, request

from .catalog import CURRENCY, find_book, list_books

bp = Blueprint("pages", __name__)


@bp.get("/")
def index():
    return render_template("index.html", books=list_books(), currency=CURRENCY)


@bp.get("/checkout")
def checkout():
    book = find_book(request.args.get("item"))
    if book is None:
        return render_template(
            "error.html",
            page_title="Book not found",
            message="Please choose a book from the shop to check out.",
        ), 404

    return render_template(
        "checkout.html", page_title="Checkout", book=book, currency=CURRENCY
    )


@bp.get("/success")
def success():
    return render_template("success.html")
