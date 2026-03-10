# Iteration 5 New Features: Trip Number (Numero di Viaggio) as primary reference
import pytest
import os

BASE_URL = os.environ.get('EXPO_PUBLIC_BACKEND_URL', '').rstrip('/')

class TestTripNumberBatchMovement:
    """NEW FEATURE: trip_number field in batch movements"""

    def test_create_batch_with_trip_number(self, api_client, auth_headers):
        """Test creating batch movement with trip_number"""
        batch_data = {
            "movement_type": "carico",
            "items": [
                {"pallet_type": "EPAL", "quantity": 20},
                {"pallet_type": "EUR", "quantity": 12}
            ],
            "client_id": "test-trip-client",
            "client_name": "TEST_Trip Client",
            "trip_number": "VG-2026-100",
            "notes": "Test trip number feature",
            "location": "Warehouse A",
            "movement_date": "20/01/2026"
        }
        
        create_response = api_client.post(
            f"{BASE_URL}/api/movements/batch",
            json=batch_data,
            headers=auth_headers
        )
        assert create_response.status_code == 200
        created_movements = create_response.json()
        
        assert len(created_movements) == 2
        
        # Verify trip_number field is saved correctly
        for movement in created_movements:
            assert 'trip_number' in movement
            assert movement['trip_number'] == "VG-2026-100"
        
        # GET to verify persistence
        get_response = api_client.get(f"{BASE_URL}/api/movements", headers=auth_headers)
        assert get_response.status_code == 200
        all_movements = get_response.json()
        
        # Find our movements
        our_movements = [m for m in all_movements if m.get('trip_number') == "VG-2026-100"]
        assert len(our_movements) >= 2
        
        print(f"✓ Batch movement with trip_number saved correctly: VG-2026-100")

    def test_create_batch_without_trip_number(self, api_client, auth_headers):
        """Test creating batch movement without trip_number (optional field)"""
        batch_data = {
            "movement_type": "scarico",
            "items": [{"pallet_type": "EPAL", "quantity": 5}],
            "client_id": "test-no-trip",
            "client_name": "TEST_No Trip Client"
        }
        
        create_response = api_client.post(
            f"{BASE_URL}/api/movements/batch",
            json=batch_data,
            headers=auth_headers
        )
        assert create_response.status_code == 200
        created_movements = create_response.json()
        
        # Should have empty string for trip_number
        assert 'trip_number' in created_movements[0]
        assert created_movements[0]['trip_number'] == ""
        
        print("✓ Batch movement without trip_number defaults to empty string")


class TestTripNumberSearch:
    """NEW FEATURE: Search by trip_number in movements list"""

    def test_search_by_trip_number_exact(self, api_client, auth_headers):
        """Test searching movements by exact trip number"""
        # Create movements with specific trip numbers
        test_trips = ["VG-2026-042", "VG-2026-043", "VG-2026-044"]
        
        for trip_num in test_trips:
            batch_data = {
                "movement_type": "carico",
                "items": [{"pallet_type": "EPAL", "quantity": 10}],
                "client_id": "test-search",
                "client_name": f"TEST_Search Client {trip_num}",
                "trip_number": trip_num
            }
            api_client.post(
                f"{BASE_URL}/api/movements/batch",
                json=batch_data,
                headers=auth_headers
            )
        
        # Search by specific trip number
        search_response = api_client.get(
            f"{BASE_URL}/api/movements?search=VG-2026-042",
            headers=auth_headers
        )
        assert search_response.status_code == 200
        results = search_response.json()
        
        # Should return only movements with VG-2026-042
        assert len(results) > 0
        for movement in results:
            assert "VG-2026-042" in movement['trip_number'] or "VG-2026-042" in movement['client_name']
        
        print(f"✓ Search by exact trip number VG-2026-042 returned {len(results)} matching movements")

    def test_search_by_trip_number_partial(self, api_client, auth_headers):
        """Test searching movements by partial trip number"""
        search_response = api_client.get(
            f"{BASE_URL}/api/movements?search=VG-2026",
            headers=auth_headers
        )
        assert search_response.status_code == 200
        results = search_response.json()
        
        # Should return all movements with VG-2026 in trip_number
        assert len(results) > 0
        for movement in results:
            search_term_found = (
                "vg-2026" in movement.get('trip_number', '').lower() or
                "vg-2026" in movement.get('client_name', '').lower()
            )
            assert search_term_found
        
        print(f"✓ Search by partial trip number VG-2026 returned {len(results)} matching movements")

    def test_search_by_client_name(self, api_client, auth_headers):
        """Test searching movements by client name (existing functionality)"""
        # Create movement with distinctive client name
        batch_data = {
            "movement_type": "carico",
            "items": [{"pallet_type": "EUR", "quantity": 8}],
            "client_id": "test-client-search",
            "client_name": "TEST_UNIQUE_CLIENT_ROSSI",
            "trip_number": "VG-2026-050"
        }
        api_client.post(
            f"{BASE_URL}/api/movements/batch",
            json=batch_data,
            headers=auth_headers
        )
        
        # Search by client name
        search_response = api_client.get(
            f"{BASE_URL}/api/movements?search=ROSSI",
            headers=auth_headers
        )
        assert search_response.status_code == 200
        results = search_response.json()
        
        # Should find the movement by client name
        matching = [m for m in results if "ROSSI" in m['client_name'].upper()]
        assert len(matching) > 0
        
        print(f"✓ Search by client name ROSSI returned {len(matching)} matching movements")

    def test_search_case_insensitive(self, api_client, auth_headers):
        """Test that search is case-insensitive"""
        # Search with lowercase
        search_response = api_client.get(
            f"{BASE_URL}/api/movements?search=vg-2026",
            headers=auth_headers
        )
        assert search_response.status_code == 200
        results_lower = search_response.json()
        
        # Search with uppercase
        search_response2 = api_client.get(
            f"{BASE_URL}/api/movements?search=VG-2026",
            headers=auth_headers
        )
        assert search_response2.status_code == 200
        results_upper = search_response2.json()
        
        # Should return same results
        assert len(results_lower) == len(results_upper)
        
        print(f"✓ Search is case-insensitive: {len(results_lower)} results for both cases")

    def test_search_empty_string_returns_all(self, api_client, auth_headers):
        """Test that empty search string returns all movements"""
        # Get all movements
        all_response = api_client.get(f"{BASE_URL}/api/movements", headers=auth_headers)
        all_movements = all_response.json()
        
        # Search with empty string
        search_response = api_client.get(
            f"{BASE_URL}/api/movements?search=",
            headers=auth_headers
        )
        search_results = search_response.json()
        
        # Should return same as all movements
        assert len(search_results) == len(all_movements)
        
        print(f"✓ Empty search returns all {len(all_movements)} movements")


class TestBackwardCompatibility:
    """BACKWARD COMPATIBILITY: Old movements without trip_number field"""

    def test_movements_without_trip_number_get_empty_string(self, api_client, auth_headers):
        """Test that GET /movements adds empty trip_number for old movements"""
        response = api_client.get(f"{BASE_URL}/api/movements", headers=auth_headers)
        assert response.status_code == 200
        movements = response.json()
        
        # All movements should have trip_number field (even if empty)
        for movement in movements:
            assert 'trip_number' in movement
            assert isinstance(movement['trip_number'], str)
        
        print(f"✓ All {len(movements)} movements have trip_number field (backward compat)")

    def test_dashboard_stats_includes_trip_number(self, api_client, auth_headers):
        """Test that dashboard stats returns movements with trip_number"""
        response = api_client.get(f"{BASE_URL}/api/dashboard/stats", headers=auth_headers)
        assert response.status_code == 200
        stats = response.json()
        
        # Check recent movements have trip_number
        if 'recent_movements' in stats and len(stats['recent_movements']) > 0:
            for movement in stats['recent_movements']:
                assert 'trip_number' in movement
        
        print("✓ Dashboard stats includes trip_number in recent movements")

    def test_reports_includes_trip_number(self, api_client, auth_headers):
        """Test that reports endpoint returns movements with trip_number"""
        response = api_client.get(f"{BASE_URL}/api/reports?period=monthly", headers=auth_headers)
        assert response.status_code == 200
        report = response.json()
        
        # Check movements in report have trip_number
        if 'movements' in report and len(report['movements']) > 0:
            for movement in report['movements']:
                assert 'trip_number' in movement
        
        print(f"✓ Reports endpoint includes trip_number in {len(report.get('movements', []))} movements")
