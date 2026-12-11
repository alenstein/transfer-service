from decimal import Decimal

from django.db import models
from django.db.models import F, Q

MIN_AMOUNT = Decimal("10.00")
MAX_AMOUNT = Decimal("1000.00")


class Customer(models.Model):
    name = models.CharField(max_length=200)
    email = models.EmailField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "customers"


class Recipient(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="recipients")
    name = models.CharField(max_length=200)
    account_details = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "recipients"
        constraints = [
            # Target for the composite FK from transfers (see migration 0002).
            models.UniqueConstraint(fields=["id", "customer"], name="recipients_id_customer_uniq"),
        ]


class Transfer(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING"
        PAID = "PAID"
        FAILED = "FAILED"
        CANCELLED = "CANCELLED"

    # No single-column index: (customer_id, created_at DESC) below already covers it.
    customer = models.ForeignKey(
        Customer, on_delete=models.PROTECT, related_name="transfers", db_index=False
    )
    # Plain column: the composite FK (recipient_id, customer_id) is added in migration 0002
    # so a transfer can never point at another customer's recipient.
    recipient = models.ForeignKey(
        Recipient, on_delete=models.PROTECT, related_name="transfers", db_constraint=False
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    fee = models.DecimalField(max_digits=12, decimal_places=2)
    total = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING, db_default=Status.PENDING
    )
    idempotency_key = models.CharField(max_length=100, null=True, blank=True, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "transfers"
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gte=MIN_AMOUNT) & Q(amount__lte=MAX_AMOUNT),
                name="transfers_amount_range",
            ),
            models.CheckConstraint(condition=Q(fee__gte=0), name="transfers_fee_non_negative"),
            models.CheckConstraint(
                condition=Q(total=F("amount") + F("fee")), name="transfers_total_matches"
            ),
            models.CheckConstraint(
                condition=Q(status__in=["PENDING", "PAID", "FAILED", "CANCELLED"]),
                name="transfers_status_valid",
            ),
        ]
        indexes = [
            models.Index(fields=["customer", "-created_at"], name="transfers_customer_created_idx"),
            models.Index(
                fields=["created_at"],
                condition=Q(status="PENDING"),
                name="transfers_pending_created_idx",
            ),
        ]
