from flask import Blueprint, render_template, request

bp = Blueprint("pages", __name__)


@bp.get("/")
def index():
    return render_template("index.html")


@bp.get("/checkout")
def checkout():
    # Just hardcoding amounts here to avoid using a database
    item = request.args.get("item")
    title = None
    amount = None
    error = None

    if item == "1":
        title = "The Art of Doing Science and Engineering"
        amount = 2300
    elif item == "2":
        title = "The Making of Prince of Persia: Journals 1985-1993"
        amount = 2500
    elif item == "3":
        title = "Working in Public: The Making and Maintenance of Open Source"
        amount = 2800
    else:
        # Included in layout view, feel free to assign error
        error = "No item selected"

    return render_template("checkout.html", title=title, amount=amount, error=error)


@bp.get("/success")
def success():
    return render_template("success.html")
