"""
Class-Based Views (DRF APIView) for SimpleJWT authentication:
- POST /api/auth/register/           -> RegisterView
- POST /api/auth/register-pharmacy/  -> RegisterPharmacyView
- POST /api/auth/login/              -> LoginView
- POST /api/auth/token/refresh/      -> TokenRefreshView (SimpleJWT)
- GET/PATCH /api/auth/me/            -> MeView
- GET /api/auth/demo-accounts/       -> DemoAccountsView
"""

from django.contrib.auth import authenticate
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from pharmacies.serializers import PharmacySerializer
from .models import User
from .serializers import PharmacyRegisterSerializer, RegisterSerializer, UserSerializer


def build_token_payload(user, pharmacy=None):
    """Generate SimpleJWT access & refresh tokens plus the user's profile."""
    refresh = RefreshToken.for_user(user)
    payload = {
        'access': str(refresh.access_token),
        'refresh': str(refresh),
        'user': UserSerializer(user).data,
    }
    if pharmacy is not None:
        payload['pharmacy'] = PharmacySerializer(pharmacy).data
    return payload


class RegisterView(APIView):
    """Create a new Patient account and return SimpleJWT tokens."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        user = serializer.save()
        return Response(build_token_payload(user), status=status.HTTP_201_CREATED)


class RegisterPharmacyView(APIView):
    """Create a Pharmacist user + their Pharmacy profile and return SimpleJWT tokens."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PharmacyRegisterSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        result = serializer.save()
        return Response(
            build_token_payload(result['user'], pharmacy=result['pharmacy']),
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    """Sign in with phone_number + password and return SimpleJWT tokens."""

    permission_classes = [AllowAny]

    def post(self, request):
        phone_number = (request.data.get('phone_number') or '').strip()
        password = request.data.get('password') or ''

        user = authenticate(request, username=phone_number, password=password)
        if user is None:
            return Response(
                {'detail': 'Invalid phone number or password.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        return Response(build_token_payload(user))


class MeView(APIView):
    """Read or update the currently signed-in user's profile."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        return Response(serializer.data)


class DemoAccountsView(APIView):
    """Return seeded demo accounts so testers can sign in in one click."""

    permission_classes = [AllowAny]

    def get(self, request):
        users = User.objects.filter(
            role__in=[User.Role.PATIENT, User.Role.PHARMACIST, User.Role.ADMIN]
        ).order_by('role', 'full_name')
        data = [
            {
                'id': str(user.id),
                'phone_number': user.phone_number,
                'full_name': user.full_name,
                'role': user.role,
                'demo_password': 'admin123' if user.role == User.Role.ADMIN else 'password123',
            }
            for user in users[:8]
        ]
        return Response(data)
