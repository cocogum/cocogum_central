from rest_framework.authentication import BaseAuthentication
from rest_framework import exceptions
from django.conf import settings
from core.jwt_utils import decode_service_jwt


class ServiceJWTAuthentication(BaseAuthentication):
    keyword = 'Bearer'

    def authenticate(self, request):
        auth_header = request.headers.get('Authorization')
        if not auth_header:
            return None
        if not auth_header.startswith(self.keyword + ' '):
            return None
        token = auth_header[len(self.keyword) + 1:].strip()
        try:
            claims = decode_service_jwt(token)
        except Exception as e:  # jwt exceptions
            raise exceptions.AuthenticationFailed(f'Invalid token: {e}')
        # Para S2S no asociamos a un User; devolvemos None user y claims en request.auth
        return (None, claims)
