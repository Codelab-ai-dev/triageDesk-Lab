from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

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


USERS_URL = "/api/users/"
TOKEN = "test-token-not-the-real-one"


@override_settings(API_TOKEN=TOKEN)
class UserListApiTests(TestCase):
    def setUp(self) -> None:
        self.client.defaults["HTTP_AUTHORIZATION"] = f"Bearer {TOKEN}"

    def test_requires_token(self) -> None:
        del self.client.defaults["HTTP_AUTHORIZATION"]

        response = self.client.get(USERS_URL)

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response["WWW-Authenticate"], "Bearer")

    def test_rejects_wrong_token(self) -> None:
        self.client.defaults["HTTP_AUTHORIZATION"] = "Bearer nope"

        self.assertEqual(self.client.get(USERS_URL).status_code, 401)

    def test_lists_only_active_users_ordered_by_username(self) -> None:
        User.objects.create_user(username="zoe", password=None)
        User.objects.create_user(username="ana", password=None)
        User.objects.create_user(username="gone", password=None, is_active=False)

        response = self.client.get(USERS_URL)

        self.assertEqual(response.status_code, 200)
        self.assertEqual([u["username"] for u in response.json()], ["ana", "zoe"])

    def test_exposes_only_id_and_username(self) -> None:
        user = User.objects.create_user(
            username="ana", password="s3cure-Passw0rd!", email="ana@example.com"
        )

        self.assertEqual(self.client.get(USERS_URL).json(), [{"id": user.pk, "username": "ana"}])

    def test_write_methods_not_allowed(self) -> None:
        user = User.objects.create_user(username="ana", password=None)

        post = self.client.post(USERS_URL, {"username": "x"}, content_type="application/json")
        put = self.client.put(f"{USERS_URL}{user.pk}/", {}, content_type="application/json")
        delete = self.client.delete(f"{USERS_URL}{user.pk}/")

        self.assertEqual(post.status_code, 405)
        self.assertIn(put.status_code, (404, 405))
        self.assertIn(delete.status_code, (404, 405))
        self.assertTrue(User.objects.filter(pk=user.pk).exists())
