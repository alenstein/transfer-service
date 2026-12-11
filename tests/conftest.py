import pytest
from rest_framework.test import APIClient

from transfers.models import Customer, Recipient


@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def customer(db):
    return Customer.objects.create(name="Ada Moyo", email="ada@example.com")


@pytest.fixture
def recipient(customer):
    return Recipient.objects.create(customer=customer, name="Ben Moyo", account_details="ACC-1")


@pytest.fixture
def other_recipient(db):
    other = Customer.objects.create(name="Cy Dube", email="cy@example.com")
    return Recipient.objects.create(customer=other, name="Di Dube", account_details="ACC-2")
