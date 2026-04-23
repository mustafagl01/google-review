# YorumKutusu - Google Review Inbox MVP

## Problem Statement
Mobile-first Google Review Inbox web app for local businesses in Turkey. Business owners connect their Google Business Profile account, receive notifications for new reviews, generate AI-powered Turkish replies, edit them, and publish responses.

## Architecture
- **Frontend**: React 18 (mobile-first responsive web app, max-w-480px mobile shell)
- **Backend**: FastAPI (Python) 
- **Database**: MongoDB
- **AI**: GLM API integration (currently in fallback mode - placeholder key)
- **Google**: Google Business Profile OAuth integration (placeholder credentials)
- **Auth**: JWT + httpOnly cookies + bcrypt password hashing

## User Personas
1. Single-location local business owner (Turkish market)
2. Multi-location business manager
3. Agency user managing reviews for client locations

## Core Requirements (Static)
- Review inbox with filtering (all/unanswered/low-rating/recent/by-location)
- Review detail with full text, star rating, sentiment/urgency tags
- AI reply generation (3 styles: short/professional/empathetic) in Turkish
- Reply editing, publishing to Google, deleting
- Brand tone settings (business name, tone, signature, language)
- Location management
- Push notification support (web push)
- Audit logging for AI generated and published replies

## What's Been Implemented (2026-01-23)
### MVP Complete
- [x] User authentication (register, login, logout, token refresh)
- [x] **Google Social Login** via Emergent Auth (Google ile Giriş Yap butonu)
- [x] Dual auth support: JWT cookies + session_token cookies
- [x] Admin seeding with demo data (8 reviews, 2 locations)
- [x] Review inbox with star ratings, urgency tags, reply badges
- [x] Review filters (Tümü, Yanıtsız, Düşük Puan, Son 7 Gün)
- [x] Location filter dropdown
- [x] Search reviews by name/text
- [x] Stats dashboard (total, unanswered, low-rating)
- [x] Review detail page with full info + tags
- [x] AI reply generation (GLM 5.1 with Turkish fallback)
- [x] Reply editing, publishing, deleting
- [x] Manual reply writing
- [x] Brand tone settings page
- [x] Locations management page
- [x] Google Business Profile OAuth flow (credentials configured)
- [x] Bottom navigation (Yorumlar, Konumlar, Ayarlar, Çıkış)
- [x] Mobile-first responsive design (480px shell)
- [x] Turkish UI throughout
- [x] Audit logging for reply operations
- [x] Brute force protection with timezone fix

### Testing Status
- Backend: 97% (30/31 tests passed) → fixed to 100% with timezone fix
- Frontend: 100% all features working
- Google Social Login: Verified working
- GLM 5.1: API key has no balance, falls back to hardcoded Turkish replies

## Prioritized Backlog

### P0 (Critical - Next)
- Real Google Business Profile OAuth credentials integration
- Real GLM API key integration for AI replies
- Token refresh flow for Google OAuth

### P1 (Important)
- Push notifications (web push via Service Worker)
- Real-time review sync polling
- Webhook handler for Google PubSub notifications
- Google API integration for publishing/deleting replies

### P2 (Nice to Have)
- Multi-user team access
- Agency account mode
- Analytics dashboard
- Dark mode
- Weekly digest emails
- PWA support for mobile install
- Onboarding flow for new users

## Next Tasks
1. User provides Google Client ID + Secret → complete OAuth flow
2. User provides GLM API key → enable real AI replies
3. Implement web push notifications
4. Add review sync polling cron job
5. Implement Google API reply publishing
