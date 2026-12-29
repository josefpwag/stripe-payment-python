from flask import Blueprint, render_template, request

from .catalog import find_book

bp = Blueprint("pages", __name__)


@bp.get("/")
def index():
    return render_template("index.html")


@bp.get("/checkout")
def checkout():
    book = find_book(request.args.get("item"))
    error = None if book else "No item selected"

    return render_template("checkout.html", book=book, error=error)


@bp.get("/success")
def success():
    return render_template("success.html")
