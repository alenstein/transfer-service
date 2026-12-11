from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import NotFound

from transfers.exceptions import Conflict
from transfers.fees import calculate_fee
from transfers.models import Transfer


def create_transfer(customer_id: int, recipient_id: int, amount: Decimal) -> Transfer:
    with transaction.atomic():
        fee = calculate_fee(amount)
        return Transfer.objects.create(
            customer_id=customer_id,
            recipient_id=recipient_id,
            amount=amount,
            fee=fee,
            total=amount + fee,
        )


def cancel_transfer(transfer_id: int) -> Transfer:
    # One conditional UPDATE: two concurrent cancels (or a cancel racing a payout)
    # cannot both succeed, and no row lock or read-then-write is needed.
    updated = Transfer.objects.filter(id=transfer_id, status=Transfer.Status.PENDING).update(
        status=Transfer.Status.CANCELLED, updated_at=timezone.now()
    )
    if updated == 0:
        if not Transfer.objects.filter(id=transfer_id).exists():
            raise NotFound("Transfer not found.")
        raise Conflict("Only PENDING transfers can be cancelled.")
    return Transfer.objects.get(id=transfer_id)
