from django.db import IntegrityError, transaction
from django.test import TestCase

from accounts.models import Account
from forks.models import Fork


class ForkModelTests(TestCase):
    def test_database_prevents_duplicate_domains_regardless_of_case(self):
        owner = Account.objects.create_user(email="owner@example.com", unique_identifier="owner", username="Owner")
        Fork.objects.create(name="First", domain="example.com", owner=owner)

        with self.assertRaises(IntegrityError), transaction.atomic():
            Fork.objects.create(name="Second", domain="EXAMPLE.COM", owner=owner)
