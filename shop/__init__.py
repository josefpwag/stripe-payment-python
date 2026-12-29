from flask import Flask

from . import pages
from .formatting import format_amount


def create_app() -> Flask:
    app = Flask(__name__)
    app.add_template_filter(format_amount)
    app.register_blueprint(pages.bp)
    return app
