from django.db import DatabaseError, connection
from rest_framework import status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from transfers import services
from transfers.exceptions import ServiceUnavailable
from transfers.models import Customer, Transfer
from transfers.serializers import TransferCreateSerializer, TransferSerializer


class HealthView(APIView):
    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
        except DatabaseError as exc:
            raise ServiceUnavailable("Database unavailable.") from exc
        return Response({"status": "ok"})


class TransferCreateView(APIView):
    def post(self, request):
        serializer = TransferCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        transfer = services.create_transfer(data["customerId"], data["recipientId"], data["amount"])
        return Response(
            TransferSerializer(transfer).data,
            status=status.HTTP_201_CREATED,
            headers={"Location": f"/transfers/{transfer.id}"},
        )


class TransferDetailView(APIView):
    def get(self, request, pk):
        try:
            transfer = Transfer.objects.get(pk=pk)
        except Transfer.DoesNotExist as exc:
            raise NotFound("Transfer not found.") from exc
        return Response(TransferSerializer(transfer).data)


class TransferCancelView(APIView):
    def patch(self, request, pk):
        return Response(TransferSerializer(services.cancel_transfer(pk)).data)


class CustomerTransfersView(APIView):
    def get(self, request, pk):
        status_filter = request.query_params.get("status")
        if status_filter is not None and status_filter not in Transfer.Status.values:
            raise ValidationError(
                {"status": [f"Must be one of: {', '.join(Transfer.Status.values)}."]}
            )
        try:
            customer = Customer.objects.get(pk=pk)
        except Customer.DoesNotExist as exc:
            raise NotFound("Customer not found.") from exc

        transfers = customer.transfers.order_by("-created_at", "-id")
        if status_filter:
            transfers = transfers.filter(status=status_filter)
        return Response(TransferSerializer(transfers, many=True).data)
