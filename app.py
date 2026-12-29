import sys

from shop import create_app
from shop.config import ConfigError

try:
    app = create_app()
except ConfigError as error:
    sys.exit(str(error))
