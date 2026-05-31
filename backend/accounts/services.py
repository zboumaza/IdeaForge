"""
Account Service Layer — Business Logic for User Operations.

WHY A SERVICE LAYER?
The spec requires: "Service layer handles all business logic (not in views)".
Views handle HTTP (request/response). Services handle the RULES.

This separation means:
- Views are thin: parse request → call service → return response
- Services are testable: no HTTP dependency, pure Python logic
- Business rules live in ONE place, not scattered across views
"""

from django.contrib.auth import get_user_model

User = get_user_model()


class AccountService:
    """Handles all business logic related to user accounts."""

    @staticmethod
    def register_user(username, email, password, **extra_fields):
        """
        Register a new user account.

        Business Rules:
        - Username must be unique (enforced at DB level)
        - Email must be unique (enforced at DB level)
        - Password is hashed before storage (handled by create_user)

        Args:
            username: Unique username
            email: Unique email
            password: Raw password (will be hashed)
            **extra_fields: Optional fields like bio, avatar_url

        Returns:
            User instance

        Raises:
            IntegrityError: If username or email already exists
        """
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            **extra_fields
        )
        return user

    @staticmethod
    def get_user_profile(user):
        """
        Retrieve the full profile of a user.

        Args:
            user: User instance (from request.user after JWT auth)

        Returns:
            User instance with all fields
        """
        return user

    @staticmethod
    def update_user_profile(user, **validated_data):
        """
        Update a user's profile fields.

        Args:
            user: User instance to update
            **validated_data: Fields to update (already validated by serializer)

        Returns:
            Updated User instance
        """
        for field, value in validated_data.items():
            setattr(user, field, value)
        user.save()
        return user
