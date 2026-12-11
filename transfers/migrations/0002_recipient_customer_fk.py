from django.db import migrations


class Migration(migrations.Migration):
    """Composite FK so a transfer's recipient must belong to the same customer.

    Django cannot declare multi-column foreign keys, so this is hand-written SQL.
    """

    dependencies = [
        ("transfers", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(
            sql=(
                "ALTER TABLE transfers ADD CONSTRAINT transfers_recipient_customer_fk "
                "FOREIGN KEY (recipient_id, customer_id) "
                "REFERENCES recipients (id, customer_id);"
            ),
            reverse_sql="ALTER TABLE transfers DROP CONSTRAINT transfers_recipient_customer_fk;",
        ),
    ]
