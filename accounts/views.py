"""
Authentication endpoints: register, login (JWT), profile, and dev demo switcher.
"""

from django.contrib.auth import authenticate
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User
from .serializers import RegisterSerializer, UserSerializer


def _build_token_payload(user):
    """Generate JWT access & refresh tokens plus the user's profile."""
    refresh = RefreshToken.for_user(user)
    return {
        'access': str(refresh.access_token),
        'refresh': str(refresh),
        'user': UserSerializer(user).data,
    }


@api_view(['POST'])
@permission_classes([AllowAny])
def register_view(request):
    """Create a new Patient or Pharmacist account and return JWT tokens."""
    serializer = RegisterSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    user = serializer.save()
    return Response(_build_token_payload(user), status=status.HTTP_201_CREATED)


@api_view(['POST'])
@permission_classes([AllowAny])
def login_view(request):
    """Sign in with phone_number + password and return JWT tokens."""
    phone_number = (request.data.get('phone_number') or '').strip()
    password = request.data.get('password') or ''

    user = authenticate(request, username=phone_number, password=password)
    if user is None:
        return Response(
            {'detail': 'Invalid phone number or password.'},
            status=status.HTTP_401_UNAUTHORIZED,
        )
    return Response(_build_token_payload(user))


@api_view(['GET', 'PATCH'])
@permission_classes([IsAuthenticated])
def me_view(request):
    """Read or update the currently signed-in user's profile."""
    if request.method == 'GET':
        return Response(UserSerializer(request.user).data)

    serializer = UserSerializer(request.user, data=request.data, partial=True)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    serializer.save()
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([AllowAny])
def demo_accounts_view(request):
    """
    Returns seeded demo accounts so testers can switch between Patient and
    Pharmacist roles in one click without typing passwords.
    """
    users = User.objects.filter(role__in=[User.Role.PATIENT, User.Role.PHARMACIST]).order_by('role', 'full_name')
    data = []
    for user in users[:6]:
        data.append({
            'id': str(user.id),
            'phone_number': user.phone_number,
            'full_name': user.full_name,
            'role': user.role,
            'demo_password': 'password123',
        })
    return Response(data)
