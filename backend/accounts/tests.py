from django.contrib.auth import get_user_model
from django.test import TestCase

from accounts.models import User
from tickets.models import Ticket


class UserModelTests(TestCase):
    def test_project_uses_custom_user_model(self) -> None:
        self.assertIs(get_user_model(), User)

    def test_ticket_assignee_references_custom_user(self) -> None:
        self.assertIs(Ticket._meta.get_field("assignee").related_model, User)

    def test_create_user_hashes_password(self) -> None:
        user = User.objects.create_user(username="agent", password="s3cure-Passw0rd!")

        self.assertNotEqual(user.password, "s3cure-Passw0rd!")
        self.assertTrue(user.check_password("s3cure-Passw0rd!"))
