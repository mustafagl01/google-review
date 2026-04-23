# Auth Testing Playbook

## Step 1: MongoDB Verification
```bash
mongosh
use google_review_inbox
db.users.find({role: "admin"}).pretty()
db.users.findOne({role: "admin"}, {password_hash: 1})
```
Verify: bcrypt hash starts with `$2b$`, indexes on users.email (unique), login_attempts.identifier

## Step 2: API Testing
```bash
API_URL="https://70ad76fb-4667-49b6-bb72-a4c76797ac7e.preview.emergentagent.com"

# Login
curl -c cookies.txt -X POST "$API_URL/api/auth/login" -H "Content-Type: application/json" -d '{"email":"admin@example.com","password":"admin123"}'

# Auth check
curl -b cookies.txt "$API_URL/api/auth/me"

# Get reviews
curl -b cookies.txt "$API_URL/api/reviews"
```

## Step 3: Frontend Testing
1. Navigate to login page
2. Enter admin credentials
3. Verify redirect to inbox
4. Click a review
5. Generate AI reply
6. Select a suggestion
7. Publish reply
