# Educational CMS Platform with Scheduled Publishing

A production-ready Admin CMS and Public Catalog API for managing educational content with multi-language support, media asset management, scheduled publishing, and role-based access control.

## 🏗️ Architecture Overview

### Tech Stack
- **Backend**: FastAPI + PostgreSQL + SQLAlchemy
- **Frontend**: React + TailwindCSS + Shadcn/UI
- **Background Worker**: Python scheduler for automated publishing
- **Database**: PostgreSQL with full constraints and indexes
- **Storage**: Local filesystem for media assets
- **Authentication**: JWT-based with RBAC

### Domain Model
```
Programs → Terms → Lessons
     ↓         ↓         ↓
   Topics   (1-N)    Assets
```

### Services
1. **Backend API** (Port 8001) - REST API with authentication and RBAC
2. **Frontend** (Port 3000) - React CMS interface
3. **Worker** - Background process for scheduled publishing
4. **PostgreSQL** (Port 5432) - Relational database

## 🚀 Quick Start

### Prerequisites
- Docker and Docker Compose
- Git

### Local Setup

1. **Clone and navigate to project**
```bash
cd /app
```

2. **Start all services**
```bash
docker compose up --build
```

This will start:
- PostgreSQL database (localhost:5432)
- Backend API (localhost:8001)
- Frontend UI (localhost:3000)
- Publishing worker (background)

3. **Run database migrations and seed data**

In a new terminal:
```bash
docker compose exec backend python seed.py
```

4. **Access the application**
- Frontend: http://localhost:3000
- Backend API Docs: http://localhost:8001/docs
- Health Check: http://localhost:8001/health

### Demo Credentials

After running the seed script:

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@cms.com | admin123 |
| Editor | editor@cms.com | editor123 |
| Viewer | viewer@cms.com | viewer123 |

## 📊 Database Schema

### Tables

**users**
- Authentication and role management
- Roles: admin, editor, viewer

**programs**
- Multi-language educational programs
- Status: draft, published, archived
- Enforced constraints on language consistency

**topics**
- Categorization system for programs
- Many-to-many with programs

**terms**
- Numbered sections within programs
- Unique term_number per program

**lessons**
- Core content units (video or article)
- Multi-language content and subtitles
- Status: draft, scheduled, published, archived
- Publishing workflow with timestamps

**program_assets & lesson_assets**
- Normalized media storage
- Variants: portrait, landscape, square, banner
- Required assets per language

### Key Constraints

✅ **Data Integrity**
- Primary language must be in available languages
- Video content must have duration
- Scheduled lessons must have publish_at timestamp
- Published content must have published_at timestamp
- Unique term numbers per program
- Unique lesson numbers per term

✅ **Indexes**
- Status and publish_at for worker queries
- Language and topic filters for catalog API
- Foreign key relationships

## 🔐 Authentication & Authorization

### Roles & Permissions

| Role | Programs | Terms | Lessons | Publishing | Users |
|------|----------|-------|---------|------------|-------|
| **Admin** | ✅ Full | ✅ Full | ✅ Full | ✅ Full | ✅ Manage |
| **Editor** | ✅ CRUD | ✅ CRUD | ✅ CRUD | ✅ Publish/Schedule | ❌ |
| **Viewer** | 👁️ Read | 👁️ Read | 👁️ Read | 👁️ Read | ❌ |

### API Authentication

All CMS endpoints require JWT token:
```bash
# Login
curl -X POST http://localhost:8001/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@cms.com","password":"admin123"}'

# Use token
curl -H "Authorization: Bearer <token>" \
  http://localhost:8001/api/programs
```

## 📝 CMS Features

### Program Management
- Create/edit programs with multi-language support
- Add topics for categorization
- Upload posters (portrait, landscape, square, banner)
- Filter by status, language, topic
- Manage program lifecycle (draft → published → archived)

### Term & Lesson Management
- Create numbered terms within programs
- Add lessons with rich metadata:
  - Content type (video/article)
  - Duration (for videos)
  - Multi-language content URLs
  - Multi-language subtitles
  - Paid/free designation
  - Thumbnail assets

### Publishing Workflow

**Draft → Scheduled → Published**

1. **Create lesson** (status: draft)
2. **Schedule** for future publishing
3. **Worker auto-publishes** at scheduled time
4. **Program auto-publishes** when first lesson publishes

**Manual Publishing**
- Immediate publish via "Publish Now" button
- Archives published content

## 🤖 Background Worker

### Publishing Worker Features

**Schedule**: Runs every 60 seconds

**Process**:
1. Queries lessons with `status = 'scheduled'` and `publish_at <= now()`
2. Uses row-level locking (`FOR UPDATE SKIP LOCKED`) for concurrency safety
3. Updates lesson status to `published` with timestamp
4. Auto-publishes parent program on first lesson publish
5. Idempotent and safe for multiple worker instances

**Monitoring**:
```bash
# Check worker logs
docker compose logs worker -f

# Worker output example
2025-01-XX XX:XX:XX - worker - INFO - Starting publishing worker...
2025-01-XX XX:XX:XX - worker - INFO - Found 1 lessons to publish
2025-01-XX XX:XX:XX - worker - INFO - Published lesson <id> - <title>
2025-01-XX XX:XX:XX - worker - INFO - Auto-published program <id> - <title>
```

## 🌐 Public Catalog API

### Endpoints

**GET /api/catalog/programs**
- Returns published programs only
- Filters: `language`, `topic_id`
- Pagination: `limit` (max 100), `offset`
- Includes: topics, assets

**GET /api/catalog/programs/{id}**
- Single published program detail
- Returns 404 if not published

**GET /api/catalog/lessons/{id}**
- Single published lesson detail
- Includes: content URLs, subtitles, assets
- Returns 404 if not published

### Cache Headers

All catalog endpoints include:
```
Cache-Control: public, max-age=300
```

### Example Usage

```bash
# List published programs
curl http://localhost:8001/api/catalog/programs?language=en&limit=10

# Get program detail
curl http://localhost:8001/api/catalog/programs/<program-id>

# Get lesson detail
curl http://localhost:8001/api/catalog/lessons/<lesson-id>
```

## 🗂️ Seed Data

The seed script creates:

- **3 Users** (admin, editor, viewer)
- **2 Programs** (Python Fundamentals, JavaScript Mastery)
- **4 Terms** (2 per program)
- **7 Lessons** (mix of videos and articles)
- **4 Topics** (Programming, Data Science, Web Dev, Mobile Dev)
- **Program & Lesson Assets** (posters and thumbnails)
- **1 Scheduled Lesson** (publishes 2 minutes after seed)

### Running the Seed

```bash
# First time setup
docker compose up -d postgres
docker compose exec backend python seed.py

# Reset and re-seed
docker compose down -v
docker compose up -d postgres
sleep 5
docker compose exec backend python seed.py
```

## 🔧 Development

### Environment Variables

**Backend (.env)**
```bash
DATABASE_URL=postgresql://cmsuser:cmspassword@postgres:5432/cms_db
JWT_SECRET=your-secret-key-change-in-production
UPLOAD_DIR=/app/uploads
CORS_ORIGINS=*
```

**Frontend (.env)**
```bash
REACT_APP_BACKEND_URL=http://localhost:8001
```

### File Upload

Media files are stored locally:
```
/app/uploads/
  ├── <uuid>.jpg
  ├── <uuid>.png
  └── ...
```

Access via: `http://localhost:8001/uploads/<filename>`

### Database Migrations

Using Alembic (optional for future schema changes):
```bash
docker compose exec backend alembic revision --autogenerate -m "description"
docker compose exec backend alembic upgrade head
```

## 🧪 Testing

### Manual Testing Flow

1. **Login** as admin@cms.com
2. **View programs** - filter by status/language/topic
3. **Create new program** with topics
4. **Add term** to program
5. **Create lesson** with all fields
6. **Schedule lesson** for 2 minutes from now
7. **Wait and verify** worker publishes it
8. **Check catalog API** shows published content
9. **Test viewer role** - read-only access

### API Testing

```bash
# Health check
curl http://localhost:8001/health

# Login and get token
TOKEN=$(curl -s -X POST http://localhost:8001/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@cms.com","password":"admin123"}' \
  | python3 -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

# List programs (authenticated)
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8001/api/programs

# Public catalog (no auth needed)
curl http://localhost:8001/api/catalog/programs
```

## 📦 Deployment

### Production Checklist

- [ ] Change `JWT_SECRET` to strong random value
- [ ] Update `DATABASE_URL` to production database
- [ ] Configure proper `CORS_ORIGINS`
- [ ] Set up SSL/TLS certificates
- [ ] Configure backup strategy for PostgreSQL
- [ ] Set up monitoring for worker process
- [ ] Configure log aggregation
- [ ] Set up CDN for `/uploads` if needed
- [ ] Review and tighten database permissions
- [ ] Enable rate limiting on public APIs

### Docker Production Build

```bash
docker compose -f docker-compose.prod.yml up -d
```

## 🏁 Project Structure

```
/app/
├── backend/
│   ├── server.py          # FastAPI application
│   ├── database.py        # SQLAlchemy setup
│   ├── models.py          # Database models
│   ├── schemas.py         # Pydantic schemas
│   ├── auth.py            # JWT authentication
│   ├── worker.py          # Publishing worker
│   ├── seed.py            # Seed script
│   ├── requirements.txt   # Python dependencies
│   ├── Dockerfile         # Backend container
│   └── .env               # Backend config
│
├── frontend/
│   ├── src/
│   │   ├── pages/
│   │   │   ├── Login.js           # Authentication
│   │   │   ├── ProgramsList.js    # Programs grid
│   │   │   ├── ProgramDetail.js   # Program editor
│   │   │   └── LessonEditor.js    # Lesson editor
│   │   ├── contexts/
│   │   │   └── AuthContext.js     # Auth state
│   │   ├── components/ui/         # Shadcn components
│   │   ├── App.js                 # Main app
│   │   └── index.css              # Global styles
│   ├── package.json       # Node dependencies
│   ├── Dockerfile         # Frontend container
│   └── .env               # Frontend config
│
├── docker-compose.yml     # Local development
└── README.md             # This file
```

## 🎯 Key Features Delivered

✅ **Database**
- PostgreSQL with full constraints and indexes
- Normalized schema for programs/terms/lessons
- Multi-language support with validation
- Asset management with variants

✅ **Backend**
- RESTful API with FastAPI
- JWT authentication with RBAC
- File upload handling
- Health check endpoint
- Structured logging

✅ **Worker**
- Scheduled publishing every 60 seconds
- Concurrent-safe with row locking
- Auto-publishes parent programs
- Comprehensive logging

✅ **Frontend**
- Modern React UI with TailwindCSS
- Role-based navigation
- Programs list with filtering
- Full CRUD for programs/terms/lessons
- Publishing controls (immediate/scheduled/archive)
- Asset management

✅ **Public API**
- Published-only content filtering
- Pagination support
- Language and topic filtering
- Cache headers for performance

✅ **Docker**
- Complete Docker Compose setup
- Separate backend, frontend, worker services
- Volume management for persistence
- Health checks

✅ **Seed Data**
- Comprehensive demo data
- Multi-language examples
- Scheduled lesson for testing
- All roles and permissions

## 🐛 Troubleshooting

**Database connection failed**
```bash
# Check if postgres is running
docker compose ps postgres

# View postgres logs
docker compose logs postgres

# Restart postgres
docker compose restart postgres
```

**Worker not publishing**
```bash
# Check worker logs
docker compose logs worker -f

# Verify scheduled lessons exist
docker compose exec backend python -c "
from database import SessionLocal
from models import Lesson
db = SessionLocal()
scheduled = db.query(Lesson).filter(Lesson.status == 'scheduled').all()
print(f'Found {len(scheduled)} scheduled lessons')
for l in scheduled:
    print(f'  - {l.title} at {l.publish_at}')
"
```

**Frontend not loading**
```bash
# Check frontend logs
docker compose logs frontend

# Verify backend URL
docker compose exec frontend env | grep REACT_APP_BACKEND_URL
```

## 📞 Support

For issues or questions:
1. Check logs: `docker compose logs [service]`
2. Verify health: `curl http://localhost:8001/health`
3. Review this README
4. Check API docs: http://localhost:8001/docs

## 📄 License

This project is built as a demonstration of a production-ready CMS system.

---

**Built with FastAPI, React, PostgreSQL, and Docker** 🚀
