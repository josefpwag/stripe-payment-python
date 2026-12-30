import stripe
from flask import Flask, current_app, render_template, request
from werkzeug.exceptions import BadHost, HTTPException


def register_error_handlers(app: Flask) -> None:
    app.register_error_handler(404, handle_not_found)
    app.register_error_handler(HTTPException, handle_bad_request)
    # The error page cannot build its links without a valid Host header
    app.register_error_handler(BadHost, lambda error: error)
    app.register_error_handler(500, handle_server_error)
    app.register_error_handler(stripe.StripeError, handle_stripe_error)


def handle_not_found(error: HTTPException):
    return _error_response(
        404, "Page not found", "We could not find the page you were looking for."
    )


def handle_bad_request(error: HTTPException):
    return _error_response(
        error.code or 400, "Bad request", "That request could not be understood."
    )


def handle_server_error(error: Exception):
    return _error_response(
        500,
        "Something went wrong",
        "If you have just paid, your payment may still have gone through. "
        "Refresh this page to check before paying again.",
    )


def handle_stripe_error(error: stripe.StripeError):
    current_app.logger.error("Stripe request failed: %r", error)
    return handle_server_error(error)


def _error_response(status: int, heading: str, message: str):
    if request.path.startswith("/api/"):
        return {"error": {"message": message}}, status

    return render_template("error.html", page_title=heading, message=message), status
