# Dashboard and Reports API tests
import pytest
import os

BASE_URL = os.environ.get('EXPO_PUBLIC_BACKEND_URL', '').rstrip('/')

class TestDashboard:
    """Dashboard stats endpoint tests"""

    def test_get_dashboard_stats(self, api_client, auth_headers):
        """Test getting dashboard statistics"""
        response = api_client.get(
            f"{BASE_URL}/api/dashboard/stats",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        
        # Verify structure
        assert 'total_loaded' in data
        assert 'total_unloaded' in data
        assert 'balance' in data
        assert 'today_movements' in data
        assert 'active_clients' in data
        assert 'by_type' in data
        assert 'recent_movements' in data
        
        # Verify types
        assert isinstance(data['total_loaded'], int)
        assert isinstance(data['total_unloaded'], int)
        assert isinstance(data['balance'], int)
        assert isinstance(data['by_type'], dict)
        assert isinstance(data['recent_movements'], list)
        
        # Verify balance calculation
        assert data['balance'] == data['total_loaded'] - data['total_unloaded']
        
        print(f"✓ Dashboard stats passed: {data['total_loaded']} loaded, {data['total_unloaded']} unloaded, balance {data['balance']}")

class TestReports:
    """Reports endpoint tests"""

    def test_get_reports_monthly(self, api_client, auth_headers):
        """Test getting monthly reports"""
        response = api_client.get(
            f"{BASE_URL}/api/reports?period=monthly",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        
        # Verify structure
        assert 'total_loaded' in data
        assert 'total_unloaded' in data
        assert 'balance' in data
        assert 'by_type' in data
        assert 'by_client' in data
        assert 'movements' in data
        
        assert isinstance(data['by_type'], dict)
        assert isinstance(data['by_client'], list)
        assert isinstance(data['movements'], list)
        
        print(f"✓ Monthly report passed: {len(data['movements'])} movements")

    def test_get_reports_weekly(self, api_client, auth_headers):
        """Test getting weekly reports"""
        response = api_client.get(
            f"{BASE_URL}/api/reports?period=weekly",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert 'total_loaded' in data
        assert 'movements' in data
        print(f"✓ Weekly report passed: {len(data['movements'])} movements")

    def test_get_reports_yearly(self, api_client, auth_headers):
        """Test getting yearly reports"""
        response = api_client.get(
            f"{BASE_URL}/api/reports?period=yearly",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert 'total_loaded' in data
        assert 'movements' in data
        print(f"✓ Yearly report passed: {len(data['movements'])} movements")

    def test_reports_by_type_structure(self, api_client, auth_headers):
        """Test that by_type contains all pallet types"""
        response = api_client.get(
            f"{BASE_URL}/api/reports?period=monthly",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        by_type = data['by_type']
        
        # Check all pallet types are present
        expected_types = ['EPAL', 'EUR', 'A PERDERE']
        for ptype in expected_types:
            assert ptype in by_type
            assert 'loaded' in by_type[ptype]
            assert 'unloaded' in by_type[ptype]
            assert 'balance' in by_type[ptype]
        
        print(f"✓ Report by_type structure verified for all pallet types")

    def test_pdf_report_download(self, api_client, auth_token):
        """NEW FEATURE: Test PDF report generation and download"""
        # Test with different periods
        for period in ['monthly', 'weekly', 'yearly']:
            response = api_client.get(
                f"{BASE_URL}/api/reports/pdf?token={auth_token}&period={period}",
                stream=True
            )
            assert response.status_code == 200
            assert response.headers['content-type'] == 'application/pdf'
            assert 'attachment' in response.headers.get('content-disposition', '')
            assert f'isoc_pallet_report_{period}' in response.headers.get('content-disposition', '')
            
            # Verify PDF content is not empty
            content = response.content
            assert len(content) > 1000, "PDF content too small, might be invalid"
            assert content.startswith(b'%PDF'), "Response is not a valid PDF"
            
            print(f"✓ PDF report download passed for period: {period}, size: {len(content)} bytes")

    def test_pdf_report_without_token(self, api_client):
        """NEW FEATURE: Test PDF endpoint rejects requests without token"""
        response = api_client.get(f"{BASE_URL}/api/reports/pdf?period=monthly")
        assert response.status_code == 401
        error = response.json()
        assert 'Token mancante' in error['detail']
        print("✓ PDF endpoint correctly rejects missing token")

    def test_pdf_report_with_invalid_token(self, api_client):
        """NEW FEATURE: Test PDF endpoint rejects invalid token"""
        response = api_client.get(
            f"{BASE_URL}/api/reports/pdf?token=invalid_token_12345&period=monthly"
        )
        assert response.status_code == 401
        error = response.json()
        assert 'Token non valido' in error['detail']
        print("✓ PDF endpoint correctly rejects invalid token")
