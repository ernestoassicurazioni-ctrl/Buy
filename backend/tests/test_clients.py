# Client API tests
import pytest
import os
import uuid

BASE_URL = os.environ.get('EXPO_PUBLIC_BACKEND_URL', '').rstrip('/')

class TestClients:
    """Client CRUD endpoint tests"""

    def test_get_clients(self, api_client, auth_headers):
        """Test getting all clients"""
        response = api_client.get(f"{BASE_URL}/api/clients", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Get clients passed: {len(data)} clients found")

    def test_create_client_and_verify(self, api_client, auth_headers):
        """Test creating a client and verify persistence"""
        client_name = f"TEST_Client_{uuid.uuid4().hex[:8]}"
        create_payload = {
            "name": client_name,
            "vat": "IT12345678901",
            "address": "Via Test 1, Milano",
            "contact": "Test Contact",
            "phone": "+39 333 1234567",
            "email": "test@client.it"
        }
        
        # Create
        create_response = api_client.post(
            f"{BASE_URL}/api/clients",
            json=create_payload,
            headers=auth_headers
        )
        assert create_response.status_code == 200
        created = create_response.json()
        assert created['name'] == client_name
        assert 'id' in created
        client_id = created['id']
        
        # Verify persistence by getting all clients
        get_response = api_client.get(f"{BASE_URL}/api/clients", headers=auth_headers)
        assert get_response.status_code == 200
        clients = get_response.json()
        found = any(c['id'] == client_id for c in clients)
        assert found, "Created client not found in list"
        print(f"✓ Create client and verify passed: {client_name}")

    def test_update_client(self, api_client, auth_headers):
        """Test updating a client"""
        # First create a client
        client_name = f"TEST_UpdateClient_{uuid.uuid4().hex[:8]}"
        create_response = api_client.post(
            f"{BASE_URL}/api/clients",
            json={"name": client_name, "vat": "IT11111111111"},
            headers=auth_headers
        )
        assert create_response.status_code == 200
        client_id = create_response.json()['id']
        
        # Update
        updated_name = f"{client_name}_UPDATED"
        update_response = api_client.put(
            f"{BASE_URL}/api/clients/{client_id}",
            json={"name": updated_name, "vat": "IT99999999999", "address": "Updated Address"},
            headers=auth_headers
        )
        assert update_response.status_code == 200
        updated = update_response.json()
        assert updated['name'] == updated_name
        assert updated['vat'] == "IT99999999999"
        print(f"✓ Update client passed: {updated_name}")

    def test_delete_client(self, api_client, auth_headers):
        """Test deleting a client"""
        # Create a client to delete
        client_name = f"TEST_DeleteClient_{uuid.uuid4().hex[:8]}"
        create_response = api_client.post(
            f"{BASE_URL}/api/clients",
            json={"name": client_name},
            headers=auth_headers
        )
        assert create_response.status_code == 200
        client_id = create_response.json()['id']
        
        # Delete
        delete_response = api_client.delete(
            f"{BASE_URL}/api/clients/{client_id}",
            headers=auth_headers
        )
        assert delete_response.status_code == 200
        
        # Verify deleted by trying to get all clients
        get_response = api_client.get(f"{BASE_URL}/api/clients", headers=auth_headers)
        clients = get_response.json()
        found = any(c['id'] == client_id for c in clients)
        assert not found, "Client still exists after deletion"
        print(f"✓ Delete client passed: {client_name}")

    def test_get_clients_without_auth(self, api_client):
        """Test that clients endpoint requires auth"""
        response = api_client.get(f"{BASE_URL}/api/clients")
        assert response.status_code == 401
        print("✓ Auth required for clients endpoint")
