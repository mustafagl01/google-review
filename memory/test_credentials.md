# Test Credentials

## Admin Account
- Email: admin@example.com
- Password: admin123
- Role: admin

## Auth Methods
1. **Email/Password**: POST /api/auth/login with email + password
2. **Google Social Login**: Click "Google ile Giriş Yap" → Emergent Auth → callback with session_id

## Auth Endpoints
- POST /api/auth/register
- POST /api/auth/login
- POST /api/auth/logout
- GET /api/auth/me
- POST /api/auth/refresh
- POST /api/auth/google/session (Emergent Google Auth)

## App URL
- Frontend: https://70ad76fb-4667-49b6-bb72-a4c76797ac7e.preview.emergentagent.com
- Backend API: https://70ad76fb-4667-49b6-bb72-a4c76797ac7e.preview.emergentagent.com/api

## API Keys
- GLM API: Has no balance - falls back to hardcoded Turkish replies
- Google OAuth: Client ID/Secret configured in .env
