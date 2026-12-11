from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import connection, transaction

from transfers.models import Customer, Recipient, Transfer

SEED_FILE = settings.BASE_DIR / "sql" / "seed.sql"


class Command(BaseCommand):
    help = "Load demo data from sql/seed.sql if the database has no data yet."

    def handle(self, *args, **options):
        if Customer.objects.exists() or Recipient.objects.exists() or Transfer.objects.exists():
            self.stdout.write("Data already present, skipping seed.")
            return

        with transaction.atomic(), connection.cursor() as cursor:
            cursor.execute(SEED_FILE.read_text())

        self.stdout.write(self.style.SUCCESS("Seed data loaded."))
