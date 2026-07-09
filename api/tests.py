import time
from django.test import TestCase
from django.urls import reverse
from django.conf import settings
from rest_framework.test import APIClient
from core.jwt_utils import create_service_jwt


class ServiceJWTTests(TestCase):
	def setUp(self):
		self.client = APIClient()

	def test_internal_ping_ok(self):
		token = create_service_jwt('registro-service')
		url = reverse('internal-ping')
		resp = self.client.get(url, HTTP_AUTHORIZATION=f'Bearer {token}')
		self.assertEqual(resp.status_code, 200)
		self.assertEqual(resp.json().get('status'), 'ok')

	def test_internal_ping_expired(self):
		token = create_service_jwt('short', ttl_seconds=1)
		time.sleep(2)
		url = reverse('internal-ping')
		resp = self.client.get(url, HTTP_AUTHORIZATION=f'Bearer {token}')
		self.assertEqual(resp.status_code, 401)
from django.test import TestCase

# Create your tests here.
