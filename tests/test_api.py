from datetime import timedelta
from decimal import Decimal
from unittest import mock

import pytest
from django.db import OperationalError
from django.utils import timezone

from transfers.fees import calculate_fee
from transfers.models import Transfer

pytestmark = pytest.mark.django_db


def create(client, customer, recipient, amount="100.00"):
    return client.post(
        "/transfers",
        {"customerId": customer.id, "recipientId": recipient.id, "amount": amount},
        format="json",
    )


def make_transfer(customer, recipient, status="PENDING"):
    amount = Decimal("100.00")
    fee = calculate_fee(amount)
    return Transfer.objects.create(
        customer=customer,
        recipient=recipient,
        amount=amount,
        fee=fee,
        total=amount + fee,
        status=status,
    )


# --- health -----------------------------------------------------------------------------


def test_health_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_reports_database_down(client):
    with mock.patch("transfers.views.connection.cursor", side_effect=OperationalError):
        response = client.get("/health")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "service_unavailable"


# --- create -----------------------------------------------------------------------------


def test_create_transfer(client, customer, recipient):
    response = create(client, customer, recipient, "101.50")

    assert response.status_code == 201
    body = response.json()
    assert response["Location"] == f"/transfers/{body['id']}"
    assert body["amount"] == "101.50"
    assert body["fee"] == "3.05"
    assert body["total"] == "104.55"
    assert body["currency"] == "USD"
    assert body["status"] == "PENDING"
    assert body["customerId"] == customer.id
    assert body["recipientId"] == recipient.id


def test_create_applies_minimum_fee(client, customer, recipient):
    body = create(client, customer, recipient, "10.00").json()
    assert (body["fee"], body["total"]) == ("2.00", "12.00")


def test_create_accepts_json_number_without_float_error(client, customer, recipient):
    response = client.post(
        "/transfers",
        data=f'{{"customerId": {customer.id}, "recipientId": {recipient.id}, "amount": 66.84}}',
        content_type="application/json",
    )
    assert response.status_code == 201
    assert response.json()["fee"] == "2.01"


@pytest.mark.parametrize("amount", ["9.99", "1000.01", "0", "-10.00", "10.005", "abc"])
def test_create_rejects_invalid_amount(client, customer, recipient, amount):
    response = create(client, customer, recipient, amount)

    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "invalid_input"
    assert "amount" in error["fields"]
    assert Transfer.objects.count() == 0


@pytest.mark.parametrize("amount", ["10.00", "1000.00"])
def test_create_accepts_amount_bounds(client, customer, recipient, amount):
    assert create(client, customer, recipient, amount).status_code == 201


def test_create_rejects_missing_fields(client):
    response = client.post("/transfers", {}, format="json")

    assert response.status_code == 400
    assert set(response.json()["error"]["fields"]) == {"customerId", "recipientId", "amount"}


def test_create_rejects_unknown_customer(client, customer, recipient):
    response = client.post(
        "/transfers",
        {"customerId": 999999, "recipientId": recipient.id, "amount": "50.00"},
        format="json",
    )
    assert response.status_code == 400
    assert "customerId" in response.json()["error"]["fields"]


def test_create_rejects_recipient_of_another_customer(client, customer, other_recipient):
    response = create(client, customer, other_recipient)

    assert response.status_code == 400
    assert "recipientId" in response.json()["error"]["fields"]
    assert Transfer.objects.count() == 0


def test_create_rejects_malformed_json(client):
    response = client.post("/transfers", data="{bad", content_type="application/json")

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_input"


# --- read -------------------------------------------------------------------------------


def test_get_transfer(client, customer, recipient):
    transfer = make_transfer(customer, recipient)

    response = client.get(f"/transfers/{transfer.id}")

    assert response.status_code == 200
    assert response.json()["id"] == transfer.id


def test_get_unknown_transfer(client):
    response = client.get("/transfers/999999")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_unknown_url_uses_error_envelope(client):
    response = client.get("/nope")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


# --- cancel -----------------------------------------------------------------------------


def test_cancel_pending_transfer(client, customer, recipient):
    transfer = make_transfer(customer, recipient)

    response = client.patch(f"/transfers/{transfer.id}/cancel")

    assert response.status_code == 200
    assert response.json()["status"] == "CANCELLED"
    transfer.refresh_from_db()
    assert transfer.status == "CANCELLED"


@pytest.mark.parametrize("status", ["PAID", "FAILED", "CANCELLED"])
def test_cancel_non_pending_transfer_conflicts(client, customer, recipient, status):
    transfer = make_transfer(customer, recipient, status=status)

    response = client.patch(f"/transfers/{transfer.id}/cancel")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"
    transfer.refresh_from_db()
    assert transfer.status == status


def test_cancel_unknown_transfer(client):
    response = client.patch("/transfers/999999/cancel")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


# --- list by customer -------------------------------------------------------------------


def test_list_customer_transfers_newest_first(client, customer, recipient, other_recipient):
    now = timezone.now()
    older = make_transfer(customer, recipient)
    newer = make_transfer(customer, recipient, status="PAID")
    Transfer.objects.filter(id=older.id).update(created_at=now - timedelta(days=1))
    Transfer.objects.filter(id=newer.id).update(created_at=now)
    make_transfer(other_recipient.customer, other_recipient)

    response = client.get(f"/customers/{customer.id}/transfers")

    assert response.status_code == 200
    assert [t["id"] for t in response.json()] == [newer.id, older.id]


def test_list_customer_transfers_filters_by_status(client, customer, recipient):
    pending = make_transfer(customer, recipient)
    make_transfer(customer, recipient, status="PAID")

    response = client.get(f"/customers/{customer.id}/transfers?status=PENDING")

    assert [t["id"] for t in response.json()] == [pending.id]


def test_list_for_customer_without_transfers_is_empty(client, customer):
    response = client.get(f"/customers/{customer.id}/transfers")

    assert response.status_code == 200
    assert response.json() == []


def test_list_rejects_unknown_status(client, customer):
    response = client.get(f"/customers/{customer.id}/transfers?status=pending")

    assert response.status_code == 400
    assert "status" in response.json()["error"]["fields"]


def test_list_unknown_customer(client):
    response = client.get("/customers/999999/transfers")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"
