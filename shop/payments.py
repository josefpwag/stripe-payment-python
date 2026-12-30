import hmac
import re
from enum import StrEnum

import stripe
from stripe.params import CustomerUpdateParamsAddress, PaymentIntentCreateParams

from .catalog import CURRENCY, Book

PAYMENT_INTENT_ID = re.compile(r"pi_[A-Za-z0-9_]+")


class PaymentState(StrEnum):
    PAID = "paid"
    PROCESSING = "processing"
    PENDING = "pending"
    NEEDS_VERIFICATION = "needs_verification"
    FAILED = "failed"


def save_customer(
    client: stripe.StripeClient,
    *,
    order_id: str,
    email: str,
    name: str,
    phone: str,
    address: CustomerUpdateParamsAddress,
) -> str:
    customer = client.v1.customers.create(
        params={"metadata": {"order_id": order_id}},
        options={"idempotency_key": f"customer-{order_id}"},
    )
    # Details can change on a retry, but the create call has to stay the same
    client.v1.customers.update(
        customer.id,
        params={
            "email": email,
            "name": name,
            "phone": phone,
            "address": address,
            "shipping": {"name": name, "phone": phone, "address": address},
        },
    )
    return customer.id


def create_payment_intent(
    client: stripe.StripeClient,
    *,
    book: Book,
    order_id: str,
    customer_id: str,
    payment_method_config: str,
) -> stripe.PaymentIntent:
    params: PaymentIntentCreateParams = {
        "amount": book.amount,
        "currency": CURRENCY,
        "customer": customer_id,
        "automatic_payment_methods": {"enabled": True},
        "description": book.title,
        "metadata": {"order_id": order_id, "book_id": book.id},
    }
    if payment_method_config:
        params["payment_method_configuration"] = payment_method_config

    return client.v1.payment_intents.create(
        params=params,
        # Creating it again for the same order returns the first one
        options={"idempotency_key": f"order-{order_id}"},
    )


def find_returned_payment_intent(
    client: stripe.StripeClient,
    payment_intent_id: str | None,
    client_secret: str | None,
) -> stripe.PaymentIntent | None:
    if not payment_intent_id or not client_secret:
        return None
    if not PAYMENT_INTENT_ID.fullmatch(payment_intent_id):
        return None

    try:
        payment_intent = client.v1.payment_intents.retrieve(payment_intent_id)
    except stripe.InvalidRequestError as error:
        if error.code == "resource_missing":
            return None
        raise

    # Knowing an ID is not enough to see someone else's payment
    if not hmac.compare_digest(
        (payment_intent.client_secret or "").encode(), client_secret.encode()
    ):
        return None
    return payment_intent


def payment_state(payment_intent: stripe.PaymentIntent) -> PaymentState:
    next_action = payment_intent.next_action
    if next_action and next_action.type == "verify_with_microdeposits":
        return PaymentState.NEEDS_VERIFICATION

    match payment_intent.status:
        case "succeeded":
            return PaymentState.PAID
        case "processing":
            return PaymentState.PROCESSING
        # Closing the PayNow QR code lands here, and the payment can still succeed
        case "requires_action":
            return PaymentState.PENDING
        case _:
            return PaymentState.FAILED
