import re
from typing import Any

import stripe
from flask import Blueprint, abort, current_app, request

from .catalog import find_book
from .payments import create_payment_intent, save_customer

UUID = re.compile(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}")
CONTACT_FIELDS = ("email", "name", "phone")
ADDRESS_FIELDS = ("line1", "line2", "city", "state", "postal_code", "country")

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

    customer = _read_customer(body)
    if customer is None:
        return _invalid_details(
            "Please fill in your email, name, phone number and address."
        )

    client = current_app.extensions["stripe"]
    try:
        customer_id = save_customer(client, order_id=order_id, **customer)
    except stripe.InvalidRequestError as error:
        if error.code == "email_invalid":
            return _invalid_details("Please enter a valid email address.")
        raise

    payment_intent = create_payment_intent(
        client,
        book=book,
        order_id=order_id,
        customer_id=customer_id,
        payment_method_config=current_app.config["STRIPE_PAYMENT_METHOD_CONFIGURATION"],
    )
    return {"clientSecret": payment_intent.client_secret}, 201


def _read_customer(body: dict) -> dict[str, Any] | None:
    customer = body.get("customer")
    if not isinstance(customer, dict) or not isinstance(customer.get("address"), dict):
        return None

    contact = {field: _read_text(customer, field) for field in CONTACT_FIELDS}
    address = {
        field: _read_text(customer["address"], field) for field in ADDRESS_FIELDS
    }
    if not all([*contact.values(), address["line1"], address["country"]]):
        return None
    return {**contact, "address": address}


def _read_text(data: dict, field: str) -> str:
    value = data.get(field)
    return value.strip() if isinstance(value, str) else ""


def _invalid_details(message: str):
    return {"error": {"type": "invalid_details", "message": message}}, 400
