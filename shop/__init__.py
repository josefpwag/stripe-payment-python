from collections.abc import Mapping
from typing import Any

import stripe
from flask import Flask

from . import api, pages
from .config import load_config
from .errors import register_error_handlers
from .formatting import format_amount
from .stripe_client import create_stripe_client


def create_app(
    config: Mapping[str, Any] | None = None,
    stripe_client: stripe.StripeClient | None = None,
) -> Flask:
    settings = dict(load_config() if config is None else config)
    # Templates can read app.config, so the secret key is kept out of it
    secret_key = settings.pop("STRIPE_SECRET_KEY")

    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 100 * 1024
    app.config.from_mapping(settings)
    app.extensions["stripe"] = stripe_client or create_stripe_client(secret_key)
    app.add_template_filter(format_amount)
    app.register_blueprint(pages.bp)
    app.register_blueprint(api.bp)
    register_error_handlers(app)
    return app
