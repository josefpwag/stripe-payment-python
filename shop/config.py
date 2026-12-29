import os
from collections.abc import Mapping


class ConfigError(RuntimeError):
    pass


def load_config(environ: Mapping[str, str] = os.environ) -> dict[str, str]:
    secret_key = environ.get("STRIPE_SECRET_KEY", "")
    publishable_key = environ.get("STRIPE_PUBLISHABLE_KEY", "")

    problems = []
    # rkcs_ keys come from `stripe sandbox create`
    if not secret_key.startswith(("sk_test_", "rk_test_", "rkcs_test_")):
        problems.append(
            "STRIPE_SECRET_KEY must be a test key (sk_test_, rk_test_ or rkcs_test_)"
        )
    if not publishable_key.startswith("pk_test_"):
        problems.append("STRIPE_PUBLISHABLE_KEY must be a test key (pk_test_)")
    if problems:
        raise ConfigError(
            "\n  - ".join(["Invalid configuration:", *problems])
            + "\nSet your Stripe test keys in .env (see .env.example)."
        )

    return {
        "STRIPE_SECRET_KEY": secret_key,
        "STRIPE_PUBLISHABLE_KEY": publishable_key,
    }
