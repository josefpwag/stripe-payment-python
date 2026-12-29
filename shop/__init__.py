from collections.abc import Mapping
from typing import Any

from flask import Flask

from . import pages
from .config import load_config
from .formatting import format_amount


def create_app(config: Mapping[str, Any] | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_mapping(load_config() if config is None else config)
    app.add_template_filter(format_amount)
    app.register_blueprint(pages.bp)
    return app
