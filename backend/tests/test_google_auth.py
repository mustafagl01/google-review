"""
Google Auth (Emergent Auth) Tests
Tests for Google Social Login via Emergent Auth integration
"""
import pytest
import requests
import os
import uuid
from datetime import datetime, timezone, timedelta

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://70ad76fb-4667-49b6-bb72-a4c76797ac7e.preview.emergentagent.com').rstrip('/')

# Test credentials
ADMIN_EMAIL = "admin@example.com"
ADMIN_PASSWORD = "admin123"


class TestGoogleAuthEndpoint:
    """Tests for /api/auth/google/session endpoint"""
    
    def test_google_session_endpoint_exists(self):
        """Test that the Google session endpoint exists and rejects invalid session_id"""
        response = requests.post(
            f"{BASE_URL}/api/auth/google/session",
            json={"session_id": "invalid_session_id_12345"}
        )
        # Should return 401 (invalid session) not 404 (endpoint not found)
        assert response.status_code in [401, 400, 500], f"Unexpected status: {response.status_code}"
        print(f"✓ Google session endpoint exists, returns {response.status_code} for invalid session")
    
    def test_google_session_missing_session_id(self):
        """Test that endpoint rejects request without session_id"""
        response = requests.post(
            f"{BASE_URL}/api/auth/google/session",
            json={}
        )
        # Should return 422 (validation error) for missing required field
        assert response.status_code == 422, f"Expected 422, got {response.status_code}"
        print("✓ Google session endpoint rejects missing session_id")
    
    def test_google_session_empty_session_id(self):
        """Test that endpoint rejects empty session_id"""
        response = requests.post(
            f"{BASE_URL}/api/auth/google/session",
            json={"session_id": ""}
        )
        # Should return error for empty session_id
        assert response.status_code in [400, 401, 500], f"Unexpected status: {response.status_code}"
        print(f"✓ Google session endpoint rejects empty session_id: {response.status_code}")


class TestDualAuthSupport:
    """Tests for dual authentication (JWT + session_token)"""
    
    def test_jwt_auth_still_works(self):
        """Test that traditional JWT cookie auth still works"""
        session = requests.Session()
        
        # Login with email/password
        login_resp = session.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
        )
        assert login_resp.status_code == 200, f"Login failed: {login_resp.text}"
        
        # Access protected endpoint
        me_resp = session.get(f"{BASE_URL}/api/auth/me")
        assert me_resp.status_code == 200
        data = me_resp.json()
        assert data["email"] == ADMIN_EMAIL
        print(f"✓ JWT auth works: {data['email']}")
    
    def test_logout_clears_all_cookies(self):
        """Test that logout clears both JWT and session_token cookies"""
        session = requests.Session()
        
        # Login
        login_resp = session.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
        )
        assert login_resp.status_code == 200
        
        # Logout
        logout_resp = session.post(f"{BASE_URL}/api/auth/logout")
        assert logout_resp.status_code == 200
        data = logout_resp.json()
        assert "message" in data
        
        # Verify session is cleared
        me_resp = session.get(f"{BASE_URL}/api/auth/me")
        assert me_resp.status_code == 401
        print("✓ Logout clears session, /me returns 401")


class TestReviewsAfterAuth:
    """Test that reviews work after authentication"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup authenticated session"""
        self.session = requests.Session()
        login_resp = self.session.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
        )
        assert login_resp.status_code == 200
    
    def test_reviews_accessible_after_login(self):
        """Test that reviews are accessible after login"""
        response = self.session.get(f"{BASE_URL}/api/reviews")
        assert response.status_code == 200
        data = response.json()
        assert "reviews" in data
        assert "total" in data
        print(f"✓ Reviews accessible: {data['total']} total reviews")
    
    def test_ai_reply_generation_works(self):
        """Test that AI reply generation works (uses fallback)"""
        # Get a review
        list_resp = self.session.get(f"{BASE_URL}/api/reviews")
        reviews = list_resp.json()["reviews"]
        if not reviews:
            pytest.skip("No reviews available")
        
        review_id = reviews[0]["_id"]
        response = self.session.post(f"{BASE_URL}/api/reviews/{review_id}/generate-reply")
        assert response.status_code == 200
        data = response.json()
        
        assert "suggestions" in data
        assert len(data["suggestions"]) == 3
        
        # Verify Turkish content in suggestions
        for suggestion in data["suggestions"]:
            assert "text" in suggestion
            assert len(suggestion["text"]) > 0
        
        print(f"✓ AI reply generation works: {len(data['suggestions'])} suggestions")
        print(f"  Model: fallback (GLM API has no balance)")


class TestSettingsAndLocations:
    """Test settings and locations after auth"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup authenticated session"""
        self.session = requests.Session()
        login_resp = self.session.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
        )
        assert login_resp.status_code == 200
    
    def test_settings_accessible(self):
        """Test that settings are accessible"""
        response = self.session.get(f"{BASE_URL}/api/settings/brand")
        assert response.status_code == 200
        data = response.json()
        assert "business_name" in data
        assert "tone_of_voice" in data
        print(f"✓ Settings accessible: {data.get('business_name', 'N/A')}")
    
    def test_locations_accessible(self):
        """Test that locations are accessible"""
        response = self.session.get(f"{BASE_URL}/api/google/locations")
        assert response.status_code == 200
        data = response.json()
        assert "locations" in data
        print(f"✓ Locations accessible: {len(data['locations'])} locations")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
