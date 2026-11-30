from django.test import TestCase
from django.urls import reverse

from accounts.models import Account
from forks.models import Fork


class ForkAdminTests(TestCase):
    admin: Account
    owner: Account
    fork: Fork

    @classmethod
    def setUpTestData(cls):
        cls.admin = Account.objects.create_superuser(
            email="admin@example.com", unique_identifier="admin", username="Admin"
        )
        cls.owner = Account.objects.create_user(email="owner@example.com", unique_identifier="owner", username="Owner")
        cls.fork = Fork.objects.create(name="Fork", domain="example.com", owner=cls.owner)

    def test_admin_can_list_and_blacklist_registration(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("admin:forks_fork_changelist"))
        self.assertContains(response, self.fork.domain)

        response = self.client.post(
            reverse("admin:forks_fork_change", args=[self.fork.pk]),
            {"name": "Fork", "domain": "example.com", "owner": self.owner.pk, "blacklisted": "on"},
        )

        self.assertEqual(response.status_code, 302)
        self.fork.refresh_from_db()
        self.assertTrue(self.fork.blacklisted)

    def test_regular_account_cannot_manage_registrations(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse("admin:forks_fork_change", args=[self.fork.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("admin:login"), response["Location"])

    def test_admin_can_create_multiple_forks_without_domains(self):
        self.client.force_login(self.admin)
        for name in ("First", "Second"):
            with self.subTest(name=name):
                response = self.client.post(
                    reverse("admin:forks_fork_add"), {"name": name, "owner": self.owner.pk, "domain": ""}
                )
                self.assertEqual(response.status_code, 302)
                self.assertTrue(Fork.objects.filter(name=name, owner=self.owner, domain="").exists())

    def test_admin_requires_name_and_owner(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse("admin:forks_fork_add"), {})
        self.assertEqual(response.status_code, 200)
        errors = response.context["adminform"].form.errors
        self.assertIn("name", errors)
        self.assertIn("owner", errors)
        self.assertNotIn("domain", errors)
