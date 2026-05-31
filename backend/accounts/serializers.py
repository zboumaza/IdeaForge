"""
Account Serializers — Convert between Python objects and JSON.

WHAT ARE SERIALIZERS?
Think of them as translators:
- When a request comes IN: JSON → Python dict (deserialization + validation)
- When a response goes OUT: Python object → JSON (serialization)

They also handle VALIDATION — making sure the data is correct before
it reaches the service layer.
"""

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import Skill

User = get_user_model()


class SkillSerializer(serializers.ModelSerializer):
    """Serializer for the Skill model."""

    class Meta:
        model = Skill
        fields = ['id', 'name', 'domain']
        read_only_fields = ['id']


class UserSerializer(serializers.ModelSerializer):
    """
    Serializer for reading user data (GET requests).
    Never exposes the password field.
    """
    skills = SkillSerializer(many=True, read_only=True)

    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'bio', 'avatar_url',
            'is_active', 'is_admin', 'role', 'skills', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'is_admin', 'created_at', 'updated_at']


class RegisterSerializer(serializers.Serializer):
    """
    Serializer for user registration (POST /api/v1/auth/register).

    Validates:
    - username: 1-50 chars, unique
    - email: valid format, unique
    - password: meets Django's password validators (min 8 chars, not too common, etc.)
    - password_confirm: must match password
    """
    username = serializers.CharField(max_length=50)
    email = serializers.EmailField(max_length=255)
    password = serializers.CharField(
        write_only=True,  # Never include password in responses
        validators=[validate_password]  # Uses Django's built-in validators
    )
    password_confirm = serializers.CharField(write_only=True)
    bio = serializers.CharField(required=False, allow_blank=True)

    def validate_username(self, value):
        """Check that the username is not already taken."""
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError('A user with this username already exists.')
        return value

    def validate_email(self, value):
        """Check that the email is not already taken."""
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError('A user with this email already exists.')
        return value

    def validate(self, attrs):
        """Cross-field validation: passwords must match."""
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({
                'password_confirm': 'Passwords do not match.'
            })
        return attrs


class LoginSerializer(serializers.Serializer):
    """
    Serializer for user login (POST /api/v1/auth/login).
    Accepts username + password, returns tokens.
    """
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)


class ProfileUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for updating user profile (PATCH /api/v1/auth/me).
    Only allows updating safe fields — not password, is_admin, etc.
    """
    skill_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False,
        write_only=True,
        help_text='List of skill UUIDs to assign to this user'
    )

    class Meta:
        model = User
        fields = ['bio', 'avatar_url', 'skill_ids']

    def update(self, instance, validated_data):
        """Update user profile and optionally set skills."""
        skill_ids = validated_data.pop('skill_ids', None)

        # Update basic fields
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.save()

        # Update skills if provided
        if skill_ids is not None:
            skills = Skill.objects.filter(id__in=skill_ids)
            instance.skills.set(skills)

        return instance
