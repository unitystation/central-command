from django.core.cache import cache
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import Account
from forks.models import Fork


class ForkAPITests(APITestCase):
    owner: Account
    other: Account

    @classmethod
    def setUpTestData(cls):
        cls.owner = Account.objects.create_user(email="owner@example.com", unique_identifier="owner", username="Owner")
        cls.other = Account.objects.create_user(email="other@example.com", unique_identifier="other", username="Other")

    def setUp(self):
        cache.clear()

    def test_registration_requires_authentication(self):
        response = self.client.post(reverse("forks:register"), {"name": "Fork", "domain": "example.com"})

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(Fork.objects.exists())

    def test_registration_is_immediate_and_owner_is_authenticated_account(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            reverse("forks:register"),
            {"name": "Fork", "domain": "EXAMPLE.com", "owner": self.other.pk, "blacklisted": True},
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        fork = Fork.objects.get(pk=response.json()["id"])
        self.assertEqual(fork.owner, self.owner)
        self.assertEqual(fork.domain, "example.com")
        self.assertEqual(fork.name, "Fork")
        self.assertFalse(fork.blacklisted)

    def test_invalid_registration_is_rejected(self):
        self.client.force_authenticate(self.owner)
        for domain in ("https://example.com", "example.com/path", "not a domain"):
            with self.subTest(domain=domain):
                response = self.client.post(reverse("forks:register"), {"name": "Fork", "domain": domain})
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        for data in ({"domain": "example.com"}, {"name": ""}, {}):
            with self.subTest(data=data):
                response = self.client.post(reverse("forks:register"), data)
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Fork.objects.exists())

    def test_multiple_forks_can_be_registered_without_domains(self):
        self.client.force_authenticate(self.owner)
        for data in ({"name": "First"}, {"name": "Second", "domain": ""}):
            with self.subTest(data=data):
                response = self.client.post(reverse("forks:register"), data)
                self.assertEqual(response.status_code, status.HTTP_201_CREATED)
                fork = Fork.objects.get(pk=response.json()["id"])
                self.assertEqual(fork.domain, "")
                self.assertEqual(fork.owner, self.owner)

    def test_blacklisted_domain_cannot_be_registered_again(self):
        Fork.objects.create(name="Blocked", domain="example.com", owner=self.other, blacklisted=True)
        self.client.force_authenticate(self.owner)

        for domain in ("example.com", "EXAMPLE.COM", "example.com."):
            with self.subTest(domain=domain):
                response = self.client.post(reverse("forks:register"), {"name": "Fork", "domain": domain})
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Fork.objects.count(), 1)

    def test_owned_list_requires_authentication(self):
        response = self.client.get(reverse("forks:list-owned"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_owned_list_excludes_other_accounts_and_reports_blacklist(self):
        owned = Fork.objects.create(name="Mine", domain="mine.example.com", owner=self.owner, blacklisted=True)
        Fork.objects.create(name="Other", domain="other.example.com", owner=self.other)
        self.client.force_authenticate(self.owner)

        response = self.client.get(reverse("forks:list-owned"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()["count"], 1)
        self.assertEqual(response.json()["results"][0]["id"], owned.pk)
        self.assertTrue(response.json()["results"][0]["blacklisted"])

    def test_owner_cannot_clear_blacklist(self):
        fork = Fork.objects.create(name="Blocked", domain="example.com", owner=self.owner, blacklisted=True)
        self.client.force_authenticate(self.owner)

        response = self.client.patch(reverse("forks:register"), {"id": fork.pk, "blacklisted": False})

        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        fork.refresh_from_db()
        self.assertTrue(fork.blacklisted)
