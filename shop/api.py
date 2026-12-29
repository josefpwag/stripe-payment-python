import re

from flask import Blueprint, abort, current_app, request

from .catalog import find_book
from .payments import create_payment_intent

UUID = re.compile(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}")

bp = Blueprint("api", __name__, url_prefix="/api")


@bp.post("/payment-intents")
def payment_intents():
    body = request.get_json()
    if not isinstance(body, dict):
        abort(400)

    book = find_book(body.get("bookId"))
    if book is None:
        return {"error": {"message": "Unknown book."}}, 400

    order_id = body.get("orderId")
    if not isinstance(order_id, str) or not UUID.fullmatch(order_id):
        return {"error": {"message": "Missing or malformed order ID."}}, 400

    payment_intent = create_payment_intent(
        current_app.extensions["stripe"],
        book=book,
        order_id=order_id,
        payment_method_config=current_app.config["STRIPE_PAYMENT_METHOD_CONFIGURATION"],
    )
    return {"clientSecret": payment_intent.client_secret}, 201
