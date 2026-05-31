"""
Account Views — HTTP Layer for Authentication & Profile.

ARCHITECTURE RULE: Views are THIN.
- Parse the HTTP request
- Call the service layer
- Format the response using the spec's envelope format

ENVELOPE FORMAT (from spec):
{
  "status": "success" | "error",
  "data": {...} | null,
  "errors": [...] | null,
  "meta": {...} | null
}
"""

from django.contrib.auth import authenticate, get_user_model
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError

from .serializers import (
    LoginSerializer,
    ProfileUpdateSerializer,
    RegisterSerializer,
    UserSerializer,
)
from .services import AccountService

User = get_user_model()


def envelope(data=None, errors=None, meta=None, http_status=status.HTTP_200_OK):
    """
    Helper to format ALL responses in the spec's envelope format.

    Args:
        data: The response payload (dict, list, or None)
        errors: List of error dicts [{"field": "...", "message": "..."}]
        meta: Pagination or other metadata
        http_status: HTTP status code

    Returns:
        DRF Response object
    """
    return Response(
        {
            'status': 'success' if errors is None else 'error',
            'data': data,
            'errors': errors,
            'meta': meta,
        },
        status=http_status
    )


def format_serializer_errors(serializer_errors):
    """
    Convert DRF's error format into the spec's error format.

    DRF gives us: {"field": ["error1", "error2"]}
    Spec wants:   [{"field": "field", "message": "error1"}, ...]
    """
    errors = []
    for field, messages in serializer_errors.items():
        for message in messages:
            errors.append({'field': field, 'message': str(message)})
    return errors


class RegisterView(APIView):
    """
    POST /api/v1/auth/register — Create a new user account.

    Anyone can register (no authentication required).
    Returns the created user's profile data.
    """
    permission_classes = [AllowAny]  # No JWT needed to register

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)

        if not serializer.is_valid():
            return envelope(
                errors=format_serializer_errors(serializer.errors),
                http_status=status.HTTP_400_BAD_REQUEST
            )

        # Extract validated data and call the service
        data = serializer.validated_data
        user = AccountService.register_user(
            username=data['username'],
            email=data['email'],
            password=data['password'],
            bio=data.get('bio', ''),
        )

        # Return the created user's profile
        user_data = UserSerializer(user).data
        return envelope(data=user_data, http_status=status.HTTP_201_CREATED)


class LoginView(APIView):
    """
    POST /api/v1/auth/login — Authenticate and get JWT tokens.

    Returns:
    - access: Short-lived token (15 min) — sent with every API request
    - refresh: Long-lived token (7 days) — used to get new access tokens
    """
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)

        if not serializer.is_valid():
            return envelope(
                errors=format_serializer_errors(serializer.errors),
                http_status=status.HTTP_400_BAD_REQUEST
            )

        # authenticate() checks username + password against the database
        user = authenticate(
            username=serializer.validated_data['username'],
            password=serializer.validated_data['password']
        )

        if user is None:
            return envelope(
                errors=[{'field': 'credentials', 'message': 'Invalid username or password.'}],
                http_status=status.HTTP_401_UNAUTHORIZED
            )

        if not user.is_active:
            return envelope(
                errors=[{'field': 'account', 'message': 'This account is deactivated.'}],
                http_status=status.HTTP_403_FORBIDDEN
            )

        # Generate JWT tokens using simplejwt
        refresh = RefreshToken.for_user(user)

        return envelope(data={
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'user': UserSerializer(user).data,
        })


class RefreshTokenView(APIView):
    """
    POST /api/v1/auth/refresh — Get a new access token using a refresh token.

    WHY?
    Access tokens expire after 15 minutes (security).
    Instead of making the user log in again, the frontend sends the
    refresh token to get a new access token.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        refresh_token = request.data.get('refresh')

        if not refresh_token:
            return envelope(
                errors=[{'field': 'refresh', 'message': 'Refresh token is required.'}],
                http_status=status.HTTP_400_BAD_REQUEST
            )

        try:
            refresh = RefreshToken(refresh_token)
            return envelope(data={
                'access': str(refresh.access_token),
            })
        except TokenError:
            return envelope(
                errors=[{'field': 'refresh', 'message': 'Invalid or expired refresh token.'}],
                http_status=status.HTTP_401_UNAUTHORIZED
            )


class LogoutView(APIView):
    """
    POST /api/v1/auth/logout — Blacklist the refresh token.

    This invalidates the refresh token so it can't be used to get
    new access tokens. The user must log in again.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get('refresh')

        if not refresh_token:
            return envelope(
                errors=[{'field': 'refresh', 'message': 'Refresh token is required.'}],
                http_status=status.HTTP_400_BAD_REQUEST
            )

        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
            return envelope(data={'message': 'Successfully logged out.'})
        except TokenError:
            return envelope(
                errors=[{'field': 'refresh', 'message': 'Invalid or expired refresh token.'}],
                http_status=status.HTTP_400_BAD_REQUEST
            )


class MeView(APIView):
    """
    GET  /api/v1/auth/me — Get the current user's profile
    PATCH /api/v1/auth/me — Update the current user's profile

    Requires authentication (JWT access token in Authorization header).
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Return the authenticated user's profile."""
        user_data = UserSerializer(request.user).data
        return envelope(data=user_data)

    def patch(self, request):
        """Update the authenticated user's profile."""
        serializer = ProfileUpdateSerializer(
            request.user,
            data=request.data,
            partial=True  # Allow updating only some fields
        )

        if not serializer.is_valid():
            return envelope(
                errors=format_serializer_errors(serializer.errors),
                http_status=status.HTTP_400_BAD_REQUEST
            )

        user = serializer.save()
        return envelope(data=UserSerializer(user).data)
