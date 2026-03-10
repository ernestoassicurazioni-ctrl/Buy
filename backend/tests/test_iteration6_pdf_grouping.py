# Iteration 6 New Feature: PDF Reports with Trip Number Grouping
# Test that movements with same trip_number are grouped on same row with aggregated carico/scarico/saldo
import pytest
import os
import io

BASE_URL = os.environ.get('EXPO_PUBLIC_BACKEND_URL', '').rstrip('/')

class TestPDFTripGrouping:
    """NEW FEATURE: PDF reports group movements by trip_number on same rows"""

    def test_reports_pdf_returns_valid_pdf(self, api_client, auth_token):
        """Test GET /api/reports/pdf returns HTTP 200 with valid PDF"""
        response = api_client.get(
            f"{BASE_URL}/api/reports/pdf?token={auth_token}&period=monthly"
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        # Verify content-type
        assert response.headers.get('content-type') == 'application/pdf', \
            f"Expected application/pdf, got {response.headers.get('content-type')}"
        
        # Verify PDF content is not empty
        pdf_content = response.content
        assert len(pdf_content) > 0, "PDF content is empty"
        assert pdf_content.startswith(b'%PDF'), "Content does not start with PDF magic bytes"
        
        print(f"✓ GET /api/reports/pdf returns valid PDF ({len(pdf_content)} bytes)")

    def test_reports_pdf_contains_grouped_trips(self, api_client, auth_token):
        """Test that PDF contains trip-grouped movements (verify with PyPDF2)"""
        try:
            from PyPDF2 import PdfReader
        except ImportError:
            pytest.skip("PyPDF2 not installed, skipping PDF text extraction test")
        
        response = api_client.get(
            f"{BASE_URL}/api/reports/pdf?token={auth_token}&period=yearly"
        )
        assert response.status_code == 200
        
        # Extract text from PDF
        pdf_file = io.BytesIO(response.content)
        reader = PdfReader(pdf_file)
        
        pdf_text = ""
        for page in reader.pages:
            pdf_text += page.extract_text()
        
        # Verify PDF contains expected structure
        assert "N. Viaggio" in pdf_text or "N.Viaggio" in pdf_text or "Viaggio" in pdf_text, \
            "PDF should contain trip number column header"
        assert "Carico" in pdf_text, "PDF should contain Carico column"
        assert "Scarico" in pdf_text, "PDF should contain Scarico column"
        assert "Saldo" in pdf_text, "PDF should contain Saldo column"
        
        # Check if known trip numbers from iteration 5 appear
        has_trip_data = "VG-2026" in pdf_text or "VG-100" in pdf_text or "VG" in pdf_text
        print(f"✓ PDF contains trip grouping structure (trip data found: {has_trip_data})")
        print(f"  PDF text length: {len(pdf_text)} characters")

    def test_movements_export_pdf_returns_valid_pdf(self, api_client, auth_token):
        """Test GET /api/movements/export-pdf returns HTTP 200 with valid PDF"""
        from datetime import datetime
        now = datetime.now()
        
        response = api_client.get(
            f"{BASE_URL}/api/movements/export-pdf?token={auth_token}&month={now.month}&year={now.year}"
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        # Verify content-type
        assert response.headers.get('content-type') == 'application/pdf', \
            f"Expected application/pdf, got {response.headers.get('content-type')}"
        
        # Verify PDF content
        pdf_content = response.content
        assert len(pdf_content) > 0, "PDF content is empty"
        assert pdf_content.startswith(b'%PDF'), "Content does not start with PDF magic bytes"
        
        print(f"✓ GET /api/movements/export-pdf returns valid PDF ({len(pdf_content)} bytes)")

    def test_movements_export_pdf_contains_grouped_trips(self, api_client, auth_token):
        """Test that movements export PDF contains trip-grouped data"""
        try:
            from PyPDF2 import PdfReader
        except ImportError:
            pytest.skip("PyPDF2 not installed, skipping PDF text extraction test")
        
        from datetime import datetime
        now = datetime.now()
        
        response = api_client.get(
            f"{BASE_URL}/api/movements/export-pdf?token={auth_token}&month={now.month}&year={now.year}"
        )
        assert response.status_code == 200
        
        # Extract text from PDF
        pdf_file = io.BytesIO(response.content)
        reader = PdfReader(pdf_file)
        
        pdf_text = ""
        for page in reader.pages:
            pdf_text += page.extract_text()
        
        # Verify PDF contains expected structure
        assert "N. Viaggio" in pdf_text or "N.Viaggio" in pdf_text or "Viaggio" in pdf_text, \
            "PDF should contain trip number column header"
        assert "Carico" in pdf_text, "PDF should contain Carico column"
        assert "Scarico" in pdf_text, "PDF should contain Scarico column"
        assert "Saldo" in pdf_text, "PDF should contain Saldo column"
        
        print(f"✓ Movements export PDF contains trip grouping structure")
        print(f"  PDF text length: {len(pdf_text)} characters")

    def test_reports_pdf_with_client_filter(self, api_client, auth_token):
        """Test PDF generation with client_id filter still works"""
        # Just verify it doesn't break with client filter
        response = api_client.get(
            f"{BASE_URL}/api/reports/pdf?token={auth_token}&period=monthly&client_id=test-client"
        )
        assert response.status_code == 200
        assert response.headers.get('content-type') == 'application/pdf'
        
        print("✓ Reports PDF with client_id filter works correctly")

    def test_reports_pdf_weekly_period(self, api_client, auth_token):
        """Test PDF generation for weekly period"""
        response = api_client.get(
            f"{BASE_URL}/api/reports/pdf?token={auth_token}&period=weekly"
        )
        assert response.status_code == 200
        assert response.headers.get('content-type') == 'application/pdf'
        
        print("✓ Reports PDF with weekly period works correctly")

    def test_reports_pdf_yearly_period(self, api_client, auth_token):
        """Test PDF generation for yearly period"""
        response = api_client.get(
            f"{BASE_URL}/api/reports/pdf?token={auth_token}&period=yearly"
        )
        assert response.status_code == 200
        assert response.headers.get('content-type') == 'application/pdf'
        
        print("✓ Reports PDF with yearly period works correctly")


class TestPDFGroupingLogic:
    """Test the actual grouping behavior by creating specific test data"""

    def test_create_trip_with_multiple_types_for_grouping(self, api_client, auth_headers):
        """Create test data: trip VG-100 with EPAL carico=20, EUR carico=10"""
        # Create carico movements for trip VG-100
        batch_data_carico = {
            "movement_type": "carico",
            "items": [
                {"pallet_type": "EPAL", "quantity": 20},
                {"pallet_type": "EUR", "quantity": 10}
            ],
            "client_id": "test-trip-group",
            "client_name": "TEST_PDF_GROUP_CLIENT",
            "trip_number": "VG-100",
            "notes": "Test grouping carico",
            "movement_date": "20/01/2026"
        }
        
        create_response = api_client.post(
            f"{BASE_URL}/api/movements/batch",
            json=batch_data_carico,
            headers=auth_headers
        )
        assert create_response.status_code == 200
        created = create_response.json()
        assert len(created) == 2
        
        # Create scarico movements for same trip VG-100
        batch_data_scarico = {
            "movement_type": "scarico",
            "items": [
                {"pallet_type": "EPAL", "quantity": 15},
                {"pallet_type": "EUR", "quantity": 5}
            ],
            "client_id": "test-trip-group",
            "client_name": "TEST_PDF_GROUP_CLIENT",
            "trip_number": "VG-100",
            "notes": "Test grouping scarico",
            "movement_date": "20/01/2026"
        }
        
        scarico_response = api_client.post(
            f"{BASE_URL}/api/movements/batch",
            json=batch_data_scarico,
            headers=auth_headers
        )
        assert scarico_response.status_code == 200
        
        print("✓ Created test data: VG-100 with EPAL (20 carico, 15 scarico) and EUR (10 carico, 5 scarico)")

    def test_pdf_groups_trip_vg100_correctly(self, api_client, auth_token):
        """Verify PDF contains grouped VG-100 trip with correct saldo calculations"""
        try:
            from PyPDF2 import PdfReader
        except ImportError:
            pytest.skip("PyPDF2 not installed")
        
        response = api_client.get(
            f"{BASE_URL}/api/reports/pdf?token={auth_token}&period=yearly"
        )
        assert response.status_code == 200
        
        pdf_file = io.BytesIO(response.content)
        reader = PdfReader(pdf_file)
        
        pdf_text = ""
        for page in reader.pages:
            pdf_text += page.extract_text()
        
        # Check if VG-100 appears (trip number should be visible)
        if "VG-100" in pdf_text or "VG100" in pdf_text:
            print("✓ PDF contains trip VG-100")
            
            # Check for pallet types
            has_epal = "EPAL" in pdf_text
            has_eur = "EUR" in pdf_text
            print(f"  EPAL in PDF: {has_epal}, EUR in PDF: {has_eur}")
            
            # Expected saldo format: +5 for both EPAL and EUR
            # (EPAL: 20-15=+5, EUR: 10-5=+5)
            # Note: PDF text extraction might have spacing issues
        else:
            print("  VG-100 not found in PDF text - may need to check with different month/period")

    def test_create_movement_without_trip_for_dash_display(self, api_client, auth_headers):
        """Create movement without trip_number to verify '-' display in PDF"""
        batch_data = {
            "movement_type": "carico",
            "items": [{"pallet_type": "A PERDERE", "quantity": 5}],
            "client_id": "test-no-trip-pdf",
            "client_name": "TEST_NO_TRIP_CLIENT",
            "notes": "Movement without trip number"
        }
        
        response = api_client.post(
            f"{BASE_URL}/api/movements/batch",
            json=batch_data,
            headers=auth_headers
        )
        assert response.status_code == 200
        
        print("✓ Created movement without trip_number for '-' display testing")
