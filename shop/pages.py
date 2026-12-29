from uuid import uuid4

from flask import Blueprint, current_app, redirect, render_template, request, url_for

from .catalog import CURRENCY, find_book, list_books
from .payments import PaymentState, find_returned_payment_intent, payment_state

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

    error = None
    if request.args.get("payment") == "failed":
        error = "Your payment was not completed. Please try again."

    page = render_template(
        "checkout.html",
        page_title="Checkout",
        book=book,
        currency=CURRENCY,
        publishable_key=current_app.config["STRIPE_PUBLISHABLE_KEY"],
        payment_method_config=current_app.config["STRIPE_PAYMENT_METHOD_CONFIGURATION"],
        # Finishing an earlier order must not start a second payment
        order_id=request.args.get("order") or str(uuid4()),
        error=error,
    )
    # A stored copy of the page would reuse an old order ID
    return page, {"Cache-Control": "no-store"}


@bp.get("/success")
def success():
    payment_intent = find_returned_payment_intent(
        current_app.extensions["stripe"],
        request.args.get("payment_intent"),
        request.args.get("payment_intent_client_secret"),
    )
    if payment_intent is None:
        return render_template(
            "error.html",
            page_title="Payment not found",
            message="We could not find a payment matching this link.",
        ), 404

    state = payment_state(payment_intent)
    book = find_book(getattr(payment_intent.metadata, "book_id", None))

    if state is PaymentState.FAILED:
        if book is None:
            return redirect(url_for(".index"))
        return redirect(url_for(".checkout", item=book.id, payment="failed"))

    page_title = "Order confirmation"
    headers = {"Cache-Control": "no-store"}
    if state is PaymentState.PENDING:
        page_title = "Waiting for your payment"
        headers["Refresh"] = "5"  # seconds until the page checks again
    elif state is PaymentState.NEEDS_VERIFICATION:
        page_title = "Verify your bank account"

    page = render_template(
        "success.html",
        page_title=page_title,
        state=state,
        payment_intent=payment_intent,
        book=book,
    )
    return page, headers
