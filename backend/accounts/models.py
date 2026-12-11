from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """Project user model.

    Identical to Django's default user for now. Defining it from the start
    means fields can be added later without swapping AUTH_USER_MODEL on a
    live database.
    """
