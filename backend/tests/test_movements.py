# Movement API tests
import pytest
import os
import uuid

BASE_URL = os.environ.get('EXPO_PUBLIC_BACKEND_URL', '').rstrip('/')

class TestMovements:
    """Movement CRUD endpoint tests"""

    def test_get_movements(self, api_client, auth_headers):
        """Test getting all movements"""
        response = api_client.get(f"{BASE_URL}/api/movements", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Get movements passed: {len(data)} movements found")

    def test_create_movement_carico(self, api_client, auth_headers):
        """Test creating a carico (load) movement"""
        movement_data = {
            "movement_type": "carico",
            "pallet_type": "EPAL",
            "quantity": 50,
            "client_id": "test-client-id",
            "client_name": "TEST_Client Carico",
            "notes": "Test carico movement",
            "location": "Milano"
        }
        
        create_response = api_client.post(
            f"{BASE_URL}/api/movements",
            json=movement_data,
            headers=auth_headers
        )
        assert create_response.status_code == 200
        created = create_response.json()
        assert created['movement_type'] == 'carico'
        assert created['quantity'] == 50
        assert 'id' in created
        
        # Verify persistence
        get_response = api_client.get(f"{BASE_URL}/api/movements", headers=auth_headers)
        movements = get_response.json()
        found = any(m['id'] == created['id'] for m in movements)
        assert found, "Created movement not found"
        print(f"✓ Create carico movement passed")

    def test_create_movement_scarico(self, api_client, auth_headers):
        """Test creating a scarico (unload) movement"""
        movement_data = {
            "movement_type": "scarico",
            "pallet_type": "EUR",
            "quantity": 30,
            "client_id": "test-client-id",
            "client_name": "TEST_Client Scarico",
            "notes": "Test scarico movement",
            "location": "Roma"
        }
        
        create_response = api_client.post(
            f"{BASE_URL}/api/movements",
            json=movement_data,
            headers=auth_headers
        )
        assert create_response.status_code == 200
        created = create_response.json()
        assert created['movement_type'] == 'scarico'
        assert created['quantity'] == 30
        print(f"✓ Create scarico movement passed")

    def test_filter_movements_by_type(self, api_client, auth_headers):
        """Test filtering movements by type"""
        # Get carico movements
        response = api_client.get(
            f"{BASE_URL}/api/movements?movement_type=carico",
            headers=auth_headers
        )
        assert response.status_code == 200
        movements = response.json()
        for m in movements:
            assert m['movement_type'] == 'carico'
        print(f"✓ Filter by carico passed: {len(movements)} movements")
        
        # Get scarico movements
        response = api_client.get(
            f"{BASE_URL}/api/movements?movement_type=scarico",
            headers=auth_headers
        )
        assert response.status_code == 200
        movements = response.json()
        for m in movements:
            assert m['movement_type'] == 'scarico'
        print(f"✓ Filter by scarico passed: {len(movements)} movements")

    def test_create_movement_invalid_quantity(self, api_client, auth_headers):
        """Test that zero/negative quantity is rejected"""
        movement_data = {
            "movement_type": "carico",
            "pallet_type": "EPAL",
            "quantity": 0,
            "client_id": "test-client-id",
            "client_name": "TEST_Client"
        }
        
        response = api_client.post(
            f"{BASE_URL}/api/movements",
            json=movement_data,
            headers=auth_headers
        )
        assert response.status_code == 400
        print("✓ Invalid quantity properly rejected")

    def test_delete_movement(self, api_client, auth_headers):
        """Test deleting a movement"""
        # Create a movement to delete
        create_response = api_client.post(
            f"{BASE_URL}/api/movements",
            json={
                "movement_type": "carico",
                "pallet_type": "A PERDERE",
                "quantity": 10,
                "client_id": "delete-test",
                "client_name": "TEST_Delete Client"
            },
            headers=auth_headers
        )
        assert create_response.status_code == 200
        movement_id = create_response.json()['id']
        
        # Delete
        delete_response = api_client.delete(
            f"{BASE_URL}/api/movements/{movement_id}",
            headers=auth_headers
        )
        assert delete_response.status_code == 200
        print(f"✓ Delete movement passed")

    def test_create_batch_movement(self, api_client, auth_headers):
        """Test creating batch movement with multiple pallet types"""
        batch_data = {
            "movement_type": "carico",
            "items": [
                {"pallet_type": "EPAL", "quantity": 10},
                {"pallet_type": "EUR", "quantity": 5},
                {"pallet_type": "A PERDERE", "quantity": 3}
            ],
            "client_id": "test-batch-client",
            "client_name": "TEST_Batch Client",
            "notes": "Batch test movement",
            "location": "Torino"
        }
        
        # Create batch
        create_response = api_client.post(
            f"{BASE_URL}/api/movements/batch",
            json=batch_data,
            headers=auth_headers
        )
        assert create_response.status_code == 200
        created_movements = create_response.json()
        
        # Verify response is array of movements
        assert isinstance(created_movements, list)
        assert len(created_movements) == 3
        
        # Verify each movement has correct data
        pallet_types_created = [m['pallet_type'] for m in created_movements]
        assert 'EPAL' in pallet_types_created
        assert 'EUR' in pallet_types_created
        assert 'A PERDERE' in pallet_types_created
        
        for movement in created_movements:
            assert movement['movement_type'] == 'carico'
            assert movement['client_name'] == 'TEST_Batch Client'
            assert movement['notes'] == 'Batch test movement'
            assert movement['location'] == 'Torino'
            assert 'id' in movement
        
        # Verify quantities
        epal_movement = next(m for m in created_movements if m['pallet_type'] == 'EPAL')
        assert epal_movement['quantity'] == 10
        eur_movement = next(m for m in created_movements if m['pallet_type'] == 'EUR')
        assert eur_movement['quantity'] == 5
        perdere_movement = next(m for m in created_movements if m['pallet_type'] == 'A PERDERE')
        assert perdere_movement['quantity'] == 3
        
        # Verify persistence - check all created movements are in the list
        get_response = api_client.get(f"{BASE_URL}/api/movements", headers=auth_headers)
        all_movements = get_response.json()
        movement_ids = [m['id'] for m in all_movements]
        
        for created in created_movements:
            assert created['id'] in movement_ids, f"Movement {created['id']} not found in list"
        
        print(f"✓ Create batch movement passed: created {len(created_movements)} individual movements")

    def test_create_batch_movement_with_zero_quantities(self, api_client, auth_headers):
        """Test that batch endpoint skips items with zero quantity"""
        batch_data = {
            "movement_type": "carico",
            "items": [
                {"pallet_type": "EPAL", "quantity": 10},
                {"pallet_type": "EUR", "quantity": 0},  # Should be skipped
                {"pallet_type": "A PERDERE", "quantity": 5}
            ],
            "client_id": "test-batch-client",
            "client_name": "TEST_Batch Zero Qty"
        }
        
        create_response = api_client.post(
            f"{BASE_URL}/api/movements/batch",
            json=batch_data,
            headers=auth_headers
        )
        assert create_response.status_code == 200
        created_movements = create_response.json()
        
        # Should only create 2 movements (EUR with 0 should be skipped)
        assert len(created_movements) == 2
        pallet_types = [m['pallet_type'] for m in created_movements]
        assert 'EUR' not in pallet_types
        print(f"✓ Batch with zero quantities passed: correctly skipped 0 quantity items")

    def test_create_batch_movement_all_zero_quantities(self, api_client, auth_headers):
        """Test that batch endpoint returns error if all items have zero quantity"""
        batch_data = {
            "movement_type": "carico",
            "items": [
                {"pallet_type": "EPAL", "quantity": 0},
                {"pallet_type": "EUR", "quantity": 0}
            ],
            "client_id": "test-batch-client",
            "client_name": "TEST_Batch All Zero"
        }
        
        create_response = api_client.post(
            f"{BASE_URL}/api/movements/batch",
            json=batch_data,
            headers=auth_headers
        )
        assert create_response.status_code == 400
        print(f"✓ Batch with all zero quantities properly rejected")


class TestMovementBalance:
    """NEW FEATURE: Balance endpoint tests"""

    def test_get_global_balance(self, api_client, auth_headers):
        """Test getting global balance without client_id filter"""
        response = api_client.get(
            f"{BASE_URL}/api/movements/balance",
            headers=auth_headers
        )
        assert response.status_code == 200
        balance = response.json()
        
        # Verify structure: should return balance for all pallet types
        assert isinstance(balance, dict)
        expected_types = ['EPAL', 'EUR', 'A PERDERE']
        for ptype in expected_types:
            assert ptype in balance
            assert isinstance(balance[ptype], int)
        
        print(f"✓ Global balance passed: EPAL={balance['EPAL']}, EUR={balance['EUR']}, A PERDERE={balance['A PERDERE']}")

    def test_get_client_specific_balance(self, api_client, auth_headers, test_client_id):
        """Test getting balance for a specific client"""
        # First create some movements for this client
        movements = [
            {"movement_type": "carico", "pallet_type": "EPAL", "quantity": 100},
            {"movement_type": "carico", "pallet_type": "EUR", "quantity": 50},
            {"movement_type": "scarico", "pallet_type": "EPAL", "quantity": 30}
        ]
        
        for mov_data in movements:
            mov_data.update({
                "client_id": test_client_id,
                "client_name": "TEST_Balance Client",
                "notes": "Balance test",
                "location": "Test"
            })
            api_client.post(f"{BASE_URL}/api/movements", json=mov_data, headers=auth_headers)
        
        # Get balance for this client
        response = api_client.get(
            f"{BASE_URL}/api/movements/balance?client_id={test_client_id}",
            headers=auth_headers
        )
        assert response.status_code == 200
        balance = response.json()
        
        # Verify calculations
        assert balance['EPAL'] == 70  # 100 - 30
        assert balance['EUR'] == 50   # 50 - 0
        assert balance['A PERDERE'] == 0  # no movements
        
        print(f"✓ Client-specific balance passed: EPAL={balance['EPAL']}, EUR={balance['EUR']}, A PERDERE={balance['A PERDERE']}")

    def test_balance_updates_after_movements(self, api_client, auth_headers):
        """Test that balance updates correctly after creating movements"""
        # Get initial balance
        initial_response = api_client.get(
            f"{BASE_URL}/api/movements/balance",
            headers=auth_headers
        )
        initial_balance = initial_response.json()
        
        # Create a carico movement
        carico_data = {
            "movement_type": "carico",
            "pallet_type": "EPAL",
            "quantity": 25,
            "client_id": "balance-test-client",
            "client_name": "TEST_Balance Update Client",
            "notes": "Testing balance update"
        }
        api_client.post(f"{BASE_URL}/api/movements", json=carico_data, headers=auth_headers)
        
        # Get updated balance
        updated_response = api_client.get(
            f"{BASE_URL}/api/movements/balance",
            headers=auth_headers
        )
        updated_balance = updated_response.json()
        
        # Verify balance increased by 25
        assert updated_balance['EPAL'] == initial_balance['EPAL'] + 25
        
        print(f"✓ Balance correctly updates after movements: {initial_balance['EPAL']} → {updated_balance['EPAL']}")
