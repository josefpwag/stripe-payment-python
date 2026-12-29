import pytest
import stripe

API_URL = "/api/payment-intents"
ORDER_ID = "3f2b8c1e-5d4a-4b6f-9e7d-1a2b3c4d5e6f"


def test_unknown_page_shows_not_found(client):
    response = client.get("/nope")

    assert response.status_code == 404
    assert "<h1>Page not found</h1>" in response.text
    assert "Back to the shop" in response.text


def test_wrong_method_shows_bad_request(client):
    response = client.post("/checkout")

    assert response.status_code == 405
    assert "<h1>Bad request</h1>" in response.text
    assert "That request could not be understood." in response.text


def test_malformed_host_is_rejected(client):
    response = client.get("/", headers={"Host": "a..b"})

    assert response.status_code == 400


@pytest.mark.parametrize(
    ("method", "path", "body", "status"),
    [
        ("GET", "/api/nope", {}, 404),
        ("GET", API_URL, {}, 405),
        ("POST", API_URL, {"data": "{", "content_type": "application/json"}, 400),
        ("POST", API_URL, {"data": {"bookId": "1"}}, 415),
        ("POST", API_URL, {"json": "1" * 100 * 1024}, 413),
    ],
)
def test_api_errors_are_json(client, method, path, body, status):
    response = client.open(path, method=method, **body)

    assert response.status_code == status
    assert list(response.json["error"]) == ["message"]


def test_stripe_error_is_logged_but_not_shown(client, stripe_client, caplog):
    stripe_client.v1.payment_intents.create.side_effect = stripe.APIError(
        "private detail", http_status=503, headers={"Request-Id": "req_123"}
    )

    response = client.post(API_URL, json={"bookId": "1", "orderId": ORDER_ID})

    assert response.status_code == 500
    assert "check before paying again" in response.json["error"]["message"]
    assert "private detail" not in response.text
    [line] = caplog.text.splitlines()
    for detail in ("APIError", "private detail", "503", "req_123"):
        assert detail in line


def test_unexpected_error_is_logged_but_not_shown(app, client, caplog):
    app.config["PROPAGATE_EXCEPTIONS"] = False

    @app.get("/broken")
    def broken():
        raise RuntimeError("private detail")

    response = client.get("/broken")

    assert response.status_code == 500
    assert "<h1>Something went wrong</h1>" in response.text
    assert "check before paying again" in response.text
    assert "private detail" not in response.text
    assert "private detail" in caplog.text
