import pytest
import requests
import os

BASE_URL = os.environ.get('EXPO_PUBLIC_BACKEND_URL', '').rstrip('/')

@pytest.fixture(scope="session")
def api_client():
    """Shared requests session"""
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    return session

@pytest.fixture(scope="session")
def test_user_token(api_client):
    """Get test user token for authenticated requests"""
    try:
        response = api_client.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": "mario@test.it", "password": "test123"}
        )
        if response.status_code == 200:
            data = response.json()
            return data.get('token')
    except Exception:
        pass
    return None

@pytest.fixture
def auth_headers(test_user_token):
    """Headers with authentication token"""
    if not test_user_token:
        pytest.skip("Test user authentication failed")
    return {"authorization": f"Bearer {test_user_token}"}
