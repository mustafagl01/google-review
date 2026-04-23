"""
Google Review Inbox API Tests
Tests for authentication, reviews, settings, locations, and AI reply generation
"""
import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://70ad76fb-4667-49b6-bb72-a4c76797ac7e.preview.emergentagent.com').rstrip('/')

# Test credentials from test_credentials.md
ADMIN_EMAIL = "admin@example.com"
ADMIN_PASSWORD = "admin123"

class TestHealthEndpoint:
    """Health check endpoint tests"""
    
    def test_health_check(self):
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert "service" in data
        print(f"✓ Health check passed: {data}")


class TestAuthentication:
    """Authentication endpoint tests"""
    
    def test_login_success(self):
        """Test login with valid admin credentials"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
        )
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        assert "id" in data
        assert data["email"] == ADMIN_EMAIL
        assert "token" in data
        assert data["role"] == "admin"
        print(f"✓ Login success: {data['email']}, role: {data['role']}")
    
    def test_login_invalid_credentials(self):
        """Test login with invalid credentials"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": "wrong@example.com", "password": "wrongpass"}
        )
        assert response.status_code == 401
        data = response.json()
        assert "detail" in data
        print(f"✓ Invalid login rejected: {data['detail']}")
    
    def test_register_new_user(self):
        """Test user registration"""
        test_email = f"TEST_user_{int(time.time())}@example.com"
        response = requests.post(
            f"{BASE_URL}/api/auth/register",
            json={
                "email": test_email,
                "password": "testpass123",
                "full_name": "Test User"
            }
        )
        assert response.status_code == 200, f"Registration failed: {response.text}"
        data = response.json()
        assert data["email"] == test_email.lower()
        assert data["full_name"] == "Test User"
        assert "token" in data
        print(f"✓ Registration success: {data['email']}")
    
    def test_register_duplicate_email(self):
        """Test registration with existing email"""
        response = requests.post(
            f"{BASE_URL}/api/auth/register",
            json={
                "email": ADMIN_EMAIL,
                "password": "testpass123",
                "full_name": "Duplicate User"
            }
        )
        assert response.status_code == 400
        data = response.json()
        assert "detail" in data
        print(f"✓ Duplicate email rejected: {data['detail']}")
    
    def test_auth_me_with_cookie(self):
        """Test /auth/me endpoint with cookie auth"""
        session = requests.Session()
        login_resp = session.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
        )
        assert login_resp.status_code == 200
        
        me_resp = session.get(f"{BASE_URL}/api/auth/me")
        assert me_resp.status_code == 200
        data = me_resp.json()
        assert data["email"] == ADMIN_EMAIL
        print(f"✓ Auth me passed: {data['email']}")
    
    def test_logout(self):
        """Test logout endpoint"""
        session = requests.Session()
        session.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
        )
        
        logout_resp = session.post(f"{BASE_URL}/api/auth/logout")
        assert logout_resp.status_code == 200
        data = logout_resp.json()
        assert "message" in data
        print(f"✓ Logout success: {data['message']}")
        
        # Verify session is cleared
        me_resp = session.get(f"{BASE_URL}/api/auth/me")
        assert me_resp.status_code == 401
        print("✓ Session cleared after logout")


class TestReviews:
    """Review endpoint tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup authenticated session"""
        self.session = requests.Session()
        login_resp = self.session.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
        )
        assert login_resp.status_code == 200, "Login failed in setup"
    
    def test_list_reviews_all(self):
        """Test listing all reviews"""
        response = self.session.get(f"{BASE_URL}/api/reviews")
        assert response.status_code == 200
        data = response.json()
        assert "reviews" in data
        assert "total" in data
        assert isinstance(data["reviews"], list)
        print(f"✓ List reviews: {data['total']} total, {len(data['reviews'])} returned")
        
        # Verify review structure
        if data["reviews"]:
            review = data["reviews"][0]
            assert "_id" in review
            assert "reviewer_name" in review
            assert "star_rating" in review
            assert "comment" in review
            assert "has_reply" in review
            assert "location_title" in review
            print(f"✓ Review structure valid: {review['reviewer_name']}")
    
    def test_list_reviews_filter_unanswered(self):
        """Test filtering unanswered reviews"""
        response = self.session.get(f"{BASE_URL}/api/reviews", params={"filter": "unanswered"})
        assert response.status_code == 200
        data = response.json()
        # All returned reviews should have has_reply=False
        for review in data["reviews"]:
            assert review["has_reply"] == False
        print(f"✓ Unanswered filter: {len(data['reviews'])} reviews")
    
    def test_list_reviews_filter_low_rating(self):
        """Test filtering low rating reviews"""
        response = self.session.get(f"{BASE_URL}/api/reviews", params={"filter": "low_rating"})
        assert response.status_code == 200
        data = response.json()
        # All returned reviews should have star_rating <= 2
        for review in data["reviews"]:
            assert review["star_rating"] <= 2
        print(f"✓ Low rating filter: {len(data['reviews'])} reviews")
    
    def test_list_reviews_filter_recent(self):
        """Test filtering recent reviews (last 7 days)"""
        response = self.session.get(f"{BASE_URL}/api/reviews", params={"filter": "recent"})
        assert response.status_code == 200
        data = response.json()
        print(f"✓ Recent filter: {len(data['reviews'])} reviews")
    
    def test_get_single_review(self):
        """Test getting a single review by ID"""
        # First get list to get an ID
        list_resp = self.session.get(f"{BASE_URL}/api/reviews")
        reviews = list_resp.json()["reviews"]
        if not reviews:
            pytest.skip("No reviews available")
        
        review_id = reviews[0]["_id"]
        response = self.session.get(f"{BASE_URL}/api/reviews/{review_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["_id"] == review_id
        assert "reviewer_name" in data
        assert "comment" in data
        assert "ai_suggestions" in data
        print(f"✓ Get single review: {data['reviewer_name']}")
    
    def test_get_review_not_found(self):
        """Test getting non-existent review"""
        response = self.session.get(f"{BASE_URL}/api/reviews/000000000000000000000000")
        assert response.status_code == 404
        print("✓ Non-existent review returns 404")


class TestAIReplyGeneration:
    """AI reply generation tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup authenticated session"""
        self.session = requests.Session()
        login_resp = self.session.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
        )
        assert login_resp.status_code == 200
    
    def test_generate_ai_reply(self):
        """Test AI reply generation for a review"""
        # Get a review ID
        list_resp = self.session.get(f"{BASE_URL}/api/reviews")
        reviews = list_resp.json()["reviews"]
        if not reviews:
            pytest.skip("No reviews available")
        
        review_id = reviews[0]["_id"]
        response = self.session.post(f"{BASE_URL}/api/reviews/{review_id}/generate-reply")
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "suggestions" in data
        assert "sentiment" in data
        assert "urgency" in data
        assert len(data["suggestions"]) == 3
        
        # Verify suggestion styles
        styles = [s["style"] for s in data["suggestions"]]
        assert "short" in styles
        assert "professional" in styles
        assert "empathetic" in styles
        
        print(f"✓ AI reply generated: {len(data['suggestions'])} suggestions")
        print(f"  Sentiment: {data['sentiment']}, Urgency: {data['urgency']}")


class TestReplyManagement:
    """Reply publish/delete tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup authenticated session"""
        self.session = requests.Session()
        login_resp = self.session.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
        )
        assert login_resp.status_code == 200
    
    def test_publish_reply(self):
        """Test publishing a reply to a review"""
        # Get an unanswered review
        list_resp = self.session.get(f"{BASE_URL}/api/reviews", params={"filter": "unanswered"})
        reviews = list_resp.json()["reviews"]
        if not reviews:
            pytest.skip("No unanswered reviews available")
        
        review_id = reviews[0]["_id"]
        reply_text = "TEST_Teşekkürler, değerli yorumunuz için!"
        
        response = self.session.put(
            f"{BASE_URL}/api/reviews/{review_id}/reply",
            json={"reply_text": reply_text}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["reply_text"] == reply_text
        print(f"✓ Reply published: {reply_text[:50]}...")
        
        # Verify reply was saved
        get_resp = self.session.get(f"{BASE_URL}/api/reviews/{review_id}")
        review = get_resp.json()
        assert review["has_reply"] == True
        assert review["current_reply_text"] == reply_text
        print("✓ Reply persisted in database")
    
    def test_delete_reply(self):
        """Test deleting a reply from a review"""
        # Get a review with reply
        list_resp = self.session.get(f"{BASE_URL}/api/reviews")
        reviews = [r for r in list_resp.json()["reviews"] if r["has_reply"]]
        if not reviews:
            pytest.skip("No reviews with replies available")
        
        review_id = reviews[0]["_id"]
        response = self.session.delete(f"{BASE_URL}/api/reviews/{review_id}/reply")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        print(f"✓ Reply deleted: {data['message']}")
        
        # Verify reply was removed
        get_resp = self.session.get(f"{BASE_URL}/api/reviews/{review_id}")
        review = get_resp.json()
        assert review["has_reply"] == False
        assert review["current_reply_text"] is None
        print("✓ Reply removal persisted")


class TestBrandSettings:
    """Brand settings tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup authenticated session"""
        self.session = requests.Session()
        login_resp = self.session.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
        )
        assert login_resp.status_code == 200
    
    def test_get_brand_settings(self):
        """Test getting brand settings"""
        response = self.session.get(f"{BASE_URL}/api/settings/brand")
        assert response.status_code == 200
        data = response.json()
        assert "business_name" in data
        assert "tone_of_voice" in data
        assert "signature_text" in data
        assert "default_language" in data
        print(f"✓ Brand settings: {data['business_name']}, tone: {data['tone_of_voice']}")
    
    def test_update_brand_settings(self):
        """Test updating brand settings"""
        new_settings = {
            "business_name": "TEST_Updated Business",
            "tone_of_voice": "Empati odaklı",
            "signature_text": "TEST_Signature",
            "default_language": "tr"
        }
        
        response = self.session.put(f"{BASE_URL}/api/settings/brand", json=new_settings)
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        print(f"✓ Settings updated: {data['message']}")
        
        # Verify settings were saved
        get_resp = self.session.get(f"{BASE_URL}/api/settings/brand")
        saved = get_resp.json()
        assert saved["business_name"] == new_settings["business_name"]
        assert saved["tone_of_voice"] == new_settings["tone_of_voice"]
        print("✓ Settings persisted in database")


class TestLocations:
    """Location endpoint tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup authenticated session"""
        self.session = requests.Session()
        login_resp = self.session.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
        )
        assert login_resp.status_code == 200
    
    def test_get_locations(self):
        """Test getting locations"""
        response = self.session.get(f"{BASE_URL}/api/google/locations")
        assert response.status_code == 200
        data = response.json()
        assert "locations" in data
        assert isinstance(data["locations"], list)
        print(f"✓ Locations: {len(data['locations'])} found")
        
        if data["locations"]:
            loc = data["locations"][0]
            assert "_id" in loc
            assert "title" in loc
            assert "address" in loc
            print(f"  First location: {loc['title']}")
    
    def test_get_google_accounts(self):
        """Test getting Google accounts"""
        response = self.session.get(f"{BASE_URL}/api/google/accounts")
        assert response.status_code == 200
        data = response.json()
        assert "accounts" in data
        print(f"✓ Google accounts: {len(data['accounts'])} connected")


class TestStats:
    """Stats endpoint tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup authenticated session"""
        self.session = requests.Session()
        login_resp = self.session.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
        )
        assert login_resp.status_code == 200
    
    def test_get_stats(self):
        """Test getting stats"""
        response = self.session.get(f"{BASE_URL}/api/stats")
        assert response.status_code == 200
        data = response.json()
        
        assert "total_reviews" in data
        assert "unanswered_reviews" in data
        assert "low_rating_reviews" in data
        assert "connected_locations" in data
        assert "average_rating" in data
        
        assert isinstance(data["total_reviews"], int)
        assert isinstance(data["unanswered_reviews"], int)
        assert isinstance(data["low_rating_reviews"], int)
        
        print(f"✓ Stats: {data['total_reviews']} total, {data['unanswered_reviews']} unanswered, {data['low_rating_reviews']} low rating")
        print(f"  Average rating: {data['average_rating']}, Locations: {data['connected_locations']}")


class TestBruteForceProtection:
    """Brute force protection tests"""
    
    def test_lockout_after_failed_attempts(self):
        """Test account lockout after 5 failed attempts"""
        session = requests.Session()
        
        # Make 5 failed login attempts
        for i in range(5):
            response = session.post(
                f"{BASE_URL}/api/auth/login",
                json={"email": "lockout_test@example.com", "password": "wrongpass"}
            )
            assert response.status_code == 401
        
        # 6th attempt should be rate limited
        response = session.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": "lockout_test@example.com", "password": "wrongpass"}
        )
        assert response.status_code == 429
        data = response.json()
        assert "15 dakika" in data["detail"] or "fazla" in data["detail"]
        print(f"✓ Brute force protection: {data['detail']}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
