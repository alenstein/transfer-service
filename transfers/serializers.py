from rest_framework import serializers

from transfers.models import MAX_AMOUNT, MIN_AMOUNT, Customer, Recipient, Transfer


class TransferCreateSerializer(serializers.Serializer):
    customerId = serializers.IntegerField(min_value=1)
    recipientId = serializers.IntegerField(min_value=1)
    amount = serializers.DecimalField(
        max_digits=6, decimal_places=2, min_value=MIN_AMOUNT, max_value=MAX_AMOUNT
    )

    def validate(self, data):
        if not Customer.objects.filter(id=data["customerId"]).exists():
            raise serializers.ValidationError({"customerId": ["Customer not found."]})
        # Mirrors the composite foreign key in the database, with a clearer message.
        if not Recipient.objects.filter(
            id=data["recipientId"], customer_id=data["customerId"]
        ).exists():
            raise serializers.ValidationError(
                {"recipientId": ["Recipient not found for this customer."]}
            )
        return data


class TransferSerializer(serializers.ModelSerializer):
    customerId = serializers.IntegerField(source="customer_id")
    recipientId = serializers.IntegerField(source="recipient_id")
    currency = serializers.SerializerMethodField()
    createdAt = serializers.DateTimeField(source="created_at")
    updatedAt = serializers.DateTimeField(source="updated_at")

    class Meta:
        model = Transfer
        fields = [
            "id",
            "customerId",
            "recipientId",
            "amount",
            "fee",
            "total",
            "currency",
            "status",
            "createdAt",
            "updatedAt",
        ]

    def get_currency(self, obj):
        return "USD"
