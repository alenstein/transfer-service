"""The database enforces the business rules on its own, even if the API is bypassed."""

from decimal import Decimal

import pytest
from django.db import IntegrityError, connection, transaction

from transfers.models import Customer, Transfer

pytestmark = pytest.mark.django_db


def insert_transfer(customer_id, recipient_id, amount, fee, total, status="PENDING"):
    with connection.cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO transfers
                (customer_id, recipient_id, amount, fee, total, status, created_at, updated_at)
            VALUES (%s, %s, %s, %s, %s, %s, now(), now())
            """,
            [customer_id, recipient_id, amount, fee, total, status],
        )


def assert_rejected(constraint, *args, **kwargs):
    with pytest.raises(IntegrityError, match=constraint), transaction.atomic():
        insert_transfer(*args, **kwargs)


def test_valid_row_is_accepted(recipient):
    insert_transfer(recipient.customer_id, recipient.id, "100.00", "3.00", "103.00")
    transfer = Transfer.objects.get()
    assert transfer.status == "PENDING"  # database default
    assert transfer.total == Decimal("103.00")


@pytest.mark.parametrize("amount", ["9.99", "1000.01"])
def test_amount_range(recipient, amount):
    assert_rejected(
        "transfers_amount_range",
        recipient.customer_id,
        recipient.id,
        amount,
        "2.00",
        str(Decimal(amount) + 2),
    )


def test_total_must_equal_amount_plus_fee(recipient):
    assert_rejected(
        "transfers_total_matches", recipient.customer_id, recipient.id, "100.00", "3.00", "104.00"
    )


def test_fee_cannot_be_negative(recipient):
    assert_rejected(
        "transfers_fee_non_negative",
        recipient.customer_id,
        recipient.id,
        "100.00",
        "-1.00",
        "99.00",
    )


def test_status_must_be_known(recipient):
    assert_rejected(
        "transfers_status_valid",
        recipient.customer_id,
        recipient.id,
        "100.00",
        "3.00",
        "103.00",
        status="REFUNDED",
    )


def test_recipient_must_belong_to_customer(customer, other_recipient):
    assert_rejected(
        "transfers_recipient_customer_fk",
        customer.id,
        other_recipient.id,
        "100.00",
        "3.00",
        "103.00",
    )


def test_customer_email_is_unique(customer):
    with pytest.raises(IntegrityError), transaction.atomic():
        Customer.objects.create(name="Copy", email=customer.email)


def test_idempotency_key_is_unique(recipient):
    fields = dict(
        customer=recipient.customer,
        recipient=recipient,
        amount=Decimal("100.00"),
        fee=Decimal("3.00"),
        total=Decimal("103.00"),
        idempotency_key="key-1",
    )
    Transfer.objects.create(**fields)
    with pytest.raises(IntegrityError), transaction.atomic():
        Transfer.objects.create(**fields)
