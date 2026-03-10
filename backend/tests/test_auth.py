# Auth API tests
import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('EXPO_PUBLIC_BACKEND_URL', '').rstrip('/')

class TestAuth:
    """Authentication endpoint tests"""

    def test_health_check(self, api_client):
        """Test health endpoint"""
        response = api_client.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data.get('status') == 'ok'
        print("✓ Health check passed")

    def test_login_existing_user(self, api_client):
        """Test login with existing test user"""
        response = api_client.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": "mario@test.it", "password": "test123"}
        )
        assert response.status_code == 200
        data = response.json()
        assert 'token' in data
        assert 'user' in data
        assert data['user']['email'] == 'mario@test.it'
        print("✓ Login with existing user passed")

    def test_login_invalid_credentials(self, api_client):
        """Test login with invalid credentials"""
        response = api_client.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": "invalid@test.it", "password": "wrongpass"}
        )
        assert response.status_code == 401
        print("✓ Invalid login properly rejected")

    def test_register_new_user(self, api_client):
        """Test user registration"""
        unique_email = f"TEST_newuser_{uuid.uuid4().hex[:8]}@test.it"
        response = api_client.post(
            f"{BASE_URL}/api/auth/register",
            json={
                "name": "Test User",
                "email": unique_email,
                "password": "testpass123",
                "company": "Test Transport"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert 'token' in data
        assert 'user' in data
        assert data['user']['email'] == unique_email.lower()
        assert data['user']['name'] == "Test User"
        print(f"✓ User registration passed: {unique_email}")

    def test_register_duplicate_email(self, api_client):
        """Test registration with existing email"""
        response = api_client.post(
            f"{BASE_URL}/api/auth/register",
            json={
                "name": "Mario Test",
                "email": "mario@test.it",
                "password": "test123"
            }
        )
        assert response.status_code == 400
        print("✓ Duplicate email properly rejected")
