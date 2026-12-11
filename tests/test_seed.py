from datetime import timedelta
from zoneinfo import ZoneInfo

import pytest
from django.conf import settings
from django.core.management import call_command
from django.db import connection
from django.db.models import Sum
from django.utils import timezone

from transfers.fees import calculate_fee
from transfers.models import Customer, Recipient, Transfer

pytestmark = pytest.mark.django_db


def run_report_queries():
    """Run sql/queries.sql and return the rows of its three SELECTs."""
    statements = [
        s for s in (settings.BASE_DIR / "sql" / "queries.sql").read_text().split(";") if s.strip()
    ]
    results = []
    with connection.cursor() as cursor:
        for statement in statements:
            cursor.execute(statement)
            if cursor.description:
                results.append(cursor.fetchall())
    return results


def test_seed_loads_expected_data():
    call_command("seed")

    assert Customer.objects.count() == 4
    assert Recipient.objects.count() == 5
    assert Transfer.objects.count() == 12
    assert set(Transfer.objects.values_list("status", flat=True)) == set(Transfer.Status.values)
    for transfer in Transfer.objects.all():
        assert transfer.fee == calculate_fee(transfer.amount)
        assert transfer.total == transfer.amount + transfer.fee
        assert transfer.recipient.customer_id == transfer.customer_id


def test_seed_is_skipped_when_data_exists():
    call_command("seed")
    call_command("seed")

    assert Customer.objects.count() == 4
    assert Transfer.objects.count() == 12


def test_report_queries():
    call_command("seed")

    stuck, monthly, never_sent = run_report_queries()

    cutoff = timezone.now() - timedelta(hours=1)
    expected_stuck = Transfer.objects.filter(status="PENDING", created_at__lt=cutoff)
    assert [row[0] for row in stuck] == list(
        expected_stuck.order_by("created_at").values_list("id", flat=True)
    )
    assert len(stuck) == 3

    harare_now = timezone.now().astimezone(ZoneInfo("Africa/Harare"))
    month_start = harare_now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    expected_monthly = (
        Transfer.objects.filter(status__in=["PENDING", "PAID"], created_at__gte=month_start)
        .values("customer_id")
        .annotate(amount=Sum("amount"), fees=Sum("fee"))
    )
    assert {row[0]: (row[3], row[4]) for row in monthly} == {
        row["customer_id"]: (row["amount"], row["fees"]) for row in expected_monthly
    }
    assert [row[1] for row in never_sent] == ["Nyasha Zulu"]
