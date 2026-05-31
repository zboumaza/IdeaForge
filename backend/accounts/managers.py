"""
Custom User Manager for IdeaForge.

WHY DO WE NEED THIS?
Django's built-in UserManager assumes the default User model.
Since we're using AbstractBaseUser (not AbstractUser), we must tell Django
HOW to create regular users and superusers. This manager does exactly that.

KEY METHODS:
- create_user(): Called when registering a new account via the API
- create_superuser(): Called when you run `python manage.py createsuperuser`
"""

from django.contrib.auth.models import BaseUserManager


class CustomUserManager(BaseUserManager):
    """
    Custom manager for the User model.
    Uses email as the unique identifier instead of the default username-only approach.
    """

    def create_user(self, username, email, password=None, **extra_fields):
        """
        Create and return a regular user.

        Args:
            username: Unique username (max 50 chars)
            email: Unique email address
            password: Raw password (will be hashed automatically)
            **extra_fields: Any additional fields (bio, avatar_url, etc.)

        Raises:
            ValueError: If username or email is not provided
        """
        if not username:
            raise ValueError('Users must have a username')
        if not email:
            raise ValueError('Users must have an email address')

        # normalize_email lowercases the domain part of the email
        # e.g., "User@EXAMPLE.COM" becomes "User@example.com"
        email = self.normalize_email(email)

        user = self.model(username=username, email=email, **extra_fields)

        # set_password() hashes the raw password using Django's PASSWORD_HASHERS
        # It NEVER stores the raw password
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, username, email, password=None, **extra_fields):
        """
        Create and return a superuser (admin).
        Superusers have is_admin=True and is_superuser=True.
        """
        extra_fields.setdefault('is_admin', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_staff', True)

        if extra_fields.get('is_admin') is not True:
            raise ValueError('Superuser must have is_admin=True.')

        return self.create_user(username, email, password, **extra_fields)
