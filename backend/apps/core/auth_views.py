from django.conf import settings
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

REFRESH_COOKIE_NAME = settings.JWT_REFRESH_COOKIE_NAME
REFRESH_COOKIE_PATH = '/api/auth/'


def _refresh_cookie_kwargs():
    return dict(
        httponly=True,
        samesite='Lax',
        secure=not settings.DEBUG,
        path=REFRESH_COOKIE_PATH,
    )


class PietraTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Embarque le rôle et l'hôtel dans le JWT pour que le frontend n'ait pas à les redemander."""

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['role'] = user.role
        token['hotel_id'] = user.hotel_id
        return token


class LoginView(TokenObtainPairView):
    """Renvoie l'access token dans le corps de la réponse et pose le refresh token en cookie httpOnly."""

    serializer_class = PietraTokenObtainPairSerializer
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        if response.status_code == 200 and 'refresh' in response.data:
            response.set_cookie(
                REFRESH_COOKIE_NAME, response.data.pop('refresh'), **_refresh_cookie_kwargs()
            )
        return response


class RefreshView(TokenRefreshView):
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        refresh_token = request.COOKIES.get(REFRESH_COOKIE_NAME)
        if not refresh_token:
            return Response({'detail': 'Refresh token cookie manquant.'}, status=401)

        serializer = self.get_serializer(data={'refresh': refresh_token})
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        response = Response(data, status=200)
        if 'refresh' in data:
            response.set_cookie(REFRESH_COOKIE_NAME, data.pop('refresh'), **_refresh_cookie_kwargs())
            response.data.pop('refresh', None)
        return response


class LogoutView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        response = Response(status=204)
        response.delete_cookie(REFRESH_COOKIE_NAME, path=REFRESH_COOKIE_PATH)
        return response
