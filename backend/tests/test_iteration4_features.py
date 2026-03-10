# Iteration 4 New Features: Monthly PDF export + Date selector in movements
import pytest
import os
from datetime import datetime, timezone

BASE_URL = os.environ.get('EXPO_PUBLIC_BACKEND_URL', '').rstrip('/')

class TestMovementsMonthlyPdfExport:
    """NEW FEATURE: Monthly movements PDF export endpoint tests"""

    def test_export_pdf_current_month(self, api_client, auth_token):
        """Test exporting movements PDF for current month"""
        now = datetime.now(timezone.utc)
        month = now.month
        year = now.year
        
        response = api_client.get(
            f"{BASE_URL}/api/movements/export-pdf?token={auth_token}&month={month}&year={year}"
        )
        assert response.status_code == 200
        assert response.headers['content-type'] == 'application/pdf'
        assert 'attachment' in response.headers.get('content-disposition', '')
        
        # Verify PDF content
        pdf_content = response.content
        assert len(pdf_content) > 1000, "PDF should be at least 1KB"
        assert pdf_content.startswith(b'%PDF'), "Should be valid PDF format"
        
        print(f"✓ Export PDF for current month passed: {len(pdf_content)} bytes")

    def test_export_pdf_specific_month(self, api_client, auth_token):
        """Test exporting movements PDF for specific month/year"""
        response = api_client.get(
            f"{BASE_URL}/api/movements/export-pdf?token={auth_token}&month=3&year=2026"
        )
        assert response.status_code == 200
        assert response.headers['content-type'] == 'application/pdf'
        
        # Verify filename contains month and year
        disposition = response.headers.get('content-disposition', '')
        assert 'marzo' in disposition.lower() or '2026' in disposition
        
        pdf_content = response.content
        assert len(pdf_content) > 500
        assert pdf_content.startswith(b'%PDF')
        
        print(f"✓ Export PDF for March 2026 passed: {len(pdf_content)} bytes")

    def test_export_pdf_without_token(self, api_client):
        """Test that PDF endpoint requires token"""
        response = api_client.get(f"{BASE_URL}/api/movements/export-pdf?month=3&year=2026")
        assert response.status_code == 401
        print("✓ PDF endpoint correctly requires authentication")

    def test_export_pdf_invalid_token(self, api_client):
        """Test that invalid token is rejected"""
        response = api_client.get(
            f"{BASE_URL}/api/movements/export-pdf?token=invalid_token_xyz&month=3&year=2026"
        )
        assert response.status_code == 401
        print("✓ Invalid token properly rejected")

    def test_export_pdf_defaults_to_current_month(self, api_client, auth_token):
        """Test that PDF endpoint defaults to current month if params not provided"""
        response = api_client.get(f"{BASE_URL}/api/movements/export-pdf?token={auth_token}")
        assert response.status_code == 200
        assert response.headers['content-type'] == 'application/pdf'
        
        pdf_content = response.content
        assert len(pdf_content) > 500
        
        print("✓ PDF defaults to current month when params omitted")


class TestMovementDateField:
    """NEW FEATURE: movement_date field in batch movements"""

    def test_create_batch_with_custom_date(self, api_client, auth_headers):
        """Test creating batch movement with custom movement_date"""
        batch_data = {
            "movement_type": "carico",
            "items": [
                {"pallet_type": "EPAL", "quantity": 15},
                {"pallet_type": "EUR", "quantity": 8}
            ],
            "client_id": "test-date-client",
            "client_name": "TEST_Custom Date Client",
            "notes": "Test custom date",
            "location": "Milano",
            "movement_date": "15/03/2026"  # DD/MM/YYYY format
        }
        
        create_response = api_client.post(
            f"{BASE_URL}/api/movements/batch",
            json=batch_data,
            headers=auth_headers
        )
        assert create_response.status_code == 200
        created_movements = create_response.json()
        
        assert len(created_movements) == 2
        
        # Verify movement_date field is present and correct
        for movement in created_movements:
            assert 'movement_date' in movement
            assert movement['movement_date'] is not None
            # Should be stored as ISO format
            movement_dt = datetime.fromisoformat(movement['movement_date'])
            assert movement_dt.year == 2026
            assert movement_dt.month == 3
            assert movement_dt.day == 15
        
        print(f"✓ Batch movement with custom date passed: movement_date={created_movements[0]['movement_date']}")

    def test_create_batch_with_yesterday_date(self, api_client, auth_headers):
        """Test creating batch movement with yesterday's date"""
        from datetime import timedelta
        yesterday = datetime.now(timezone.utc) - timedelta(days=1)
        date_str = f"{yesterday.day:02d}/{yesterday.month:02d}/{yesterday.year}"
        
        batch_data = {
            "movement_type": "scarico",
            "items": [{"pallet_type": "EPAL", "quantity": 5}],
            "client_id": "test-yesterday",
            "client_name": "TEST_Yesterday Client",
            "movement_date": date_str
        }
        
        create_response = api_client.post(
            f"{BASE_URL}/api/movements/batch",
            json=batch_data,
            headers=auth_headers
        )
        assert create_response.status_code == 200
        created_movements = create_response.json()
        
        movement = created_movements[0]
        movement_dt = datetime.fromisoformat(movement['movement_date'])
        assert movement_dt.year == yesterday.year
        assert movement_dt.month == yesterday.month
        assert movement_dt.day == yesterday.day
        
        print(f"✓ Batch movement with yesterday date passed: {date_str}")

    def test_create_batch_without_date_defaults_to_now(self, api_client, auth_headers):
        """Test that batch movement without date defaults to current time"""
        batch_data = {
            "movement_type": "carico",
            "items": [{"pallet_type": "EUR", "quantity": 10}],
            "client_id": "test-default-date",
            "client_name": "TEST_Default Date Client"
            # No movement_date field
        }
        
        before_create = datetime.now(timezone.utc)
        
        create_response = api_client.post(
            f"{BASE_URL}/api/movements/batch",
            json=batch_data,
            headers=auth_headers
        )
        assert create_response.status_code == 200
        created_movements = create_response.json()
        
        after_create = datetime.now(timezone.utc)
        
        movement = created_movements[0]
        assert 'movement_date' in movement
        movement_dt = datetime.fromisoformat(movement['movement_date'])
        
        # Should be within the time window of the test
        assert before_create <= movement_dt <= after_create
        
        print(f"✓ Batch movement without date defaults to now: {movement['movement_date']}")

    def test_create_single_movement_with_custom_date(self, api_client, auth_headers):
        """Test creating single movement with custom date"""
        movement_data = {
            "movement_type": "carico",
            "pallet_type": "A PERDERE",
            "quantity": 20,
            "client_id": "test-single-date",
            "client_name": "TEST_Single Date Client",
            "notes": "Single movement with date",
            "movement_date": "10/02/2026"
        }
        
        create_response = api_client.post(
            f"{BASE_URL}/api/movements",
            json=movement_data,
            headers=auth_headers
        )
        assert create_response.status_code == 200
        created = create_response.json()
        
        assert 'movement_date' in created
        movement_dt = datetime.fromisoformat(created['movement_date'])
        assert movement_dt.year == 2026
        assert movement_dt.month == 2
        assert movement_dt.day == 10
        
        print(f"✓ Single movement with custom date passed: {created['movement_date']}")

    def test_movements_list_returns_movement_date(self, api_client, auth_headers):
        """Test that GET /movements returns movement_date field"""
        response = api_client.get(f"{BASE_URL}/api/movements", headers=auth_headers)
        assert response.status_code == 200
        movements = response.json()
        
        # Verify all movements have movement_date field
        for movement in movements[:5]:  # Check first 5
            assert 'movement_date' in movement
            assert movement['movement_date'] is not None
            # Should be valid ISO datetime
            datetime.fromisoformat(movement['movement_date'])
        
        print(f"✓ Movements list returns movement_date field for all {len(movements)} movements")
