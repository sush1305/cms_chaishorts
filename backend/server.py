from fastapi import FastAPI, APIRouter, Depends, HTTPException, status, UploadFile, File, Query
from fastapi.staticfiles import StaticFiles
from starlette.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_, or_, desc
from typing import List, Optional
from pathlib import Path
import os
import logging
import uuid
import shutil
from datetime import datetime, timezone

from database import get_db, engine, Base
from models import User, Program, Term, Lesson, Topic, ProgramAsset, LessonAsset
from schemas import *
from auth import hash_password, verify_password, create_access_token, get_current_user, require_role

# Create tables
Base.metadata.create_all(bind=engine)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create upload directory
UPLOAD_DIR = Path(os.environ.get('UPLOAD_DIR', '/app/uploads'))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Create the main app
app = FastAPI(title="CMS API")

# Mount static files for uploads
app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")

# Create API router
api_router = APIRouter(prefix="/api")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health check
@app.get("/health")
async def health_check(db: Session = Depends(get_db)):
    try:
        db.execute("SELECT 1")
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Database connection failed")

# ==================== AUTH ENDPOINTS ====================

@api_router.post("/auth/register", response_model=TokenResponse)
async def register(user_data: UserCreate, db: Session = Depends(get_db)):
    # Check if user exists
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Validate role
    if user_data.role not in ['admin', 'editor', 'viewer']:
        raise HTTPException(status_code=400, detail="Invalid role")
    
    # Create user
    user = User(
        email=user_data.email,
        password_hash=hash_password(user_data.password),
        role=user_data.role
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    # Create token
    token = create_access_token(str(user.id), user.email, user.role)
    
    return TokenResponse(
        access_token=token,
        user=UserResponse.model_validate(user)
    )

@api_router.post("/auth/login", response_model=TokenResponse)
async def login(credentials: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == credentials.email).first()
    
    if not user or not verify_password(credentials.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    token = create_access_token(str(user.id), user.email, user.role)
    
    return TokenResponse(
        access_token=token,
        user=UserResponse.model_validate(user)
    )

@api_router.get("/auth/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    return UserResponse.model_validate(current_user)

# ==================== TOPICS ENDPOINTS ====================

@api_router.post("/topics", response_model=TopicResponse, dependencies=[Depends(require_role('admin', 'editor'))])
async def create_topic(topic_data: TopicCreate, db: Session = Depends(get_db)):
    # Check if topic exists
    existing = db.query(Topic).filter(Topic.name == topic_data.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Topic already exists")
    
    topic = Topic(name=topic_data.name)
    db.add(topic)
    db.commit()
    db.refresh(topic)
    return TopicResponse.model_validate(topic)

@api_router.get("/topics", response_model=List[TopicResponse])
async def list_topics(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    topics = db.query(Topic).all()
    return [TopicResponse.model_validate(t) for t in topics]

# ==================== UPLOAD ENDPOINT ====================

@api_router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    current_user: User = Depends(require_role('admin', 'editor'))
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")
    
    # Generate unique filename
    file_ext = Path(file.filename).suffix
    unique_filename = f"{uuid.uuid4()}{file_ext}"
    file_path = UPLOAD_DIR / unique_filename
    
    # Save file
    with file_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    # Return URL
    return {"url": f"/uploads/{unique_filename}"}

# ==================== PROGRAMS ENDPOINTS ====================

@api_router.post("/programs", response_model=ProgramResponse, dependencies=[Depends(require_role('admin', 'editor'))])
async def create_program(program_data: ProgramCreate, db: Session = Depends(get_db)):
    program = Program(
        title=program_data.title,
        description=program_data.description,
        language_primary=program_data.language_primary,
        languages_available=program_data.languages_available,
        status='draft'
    )
    
    # Add topics
    if program_data.topic_ids:
        topics = db.query(Topic).filter(Topic.id.in_(program_data.topic_ids)).all()
        program.topics = topics
    
    db.add(program)
    db.commit()
    db.refresh(program)
    return ProgramResponse.model_validate(program)

@api_router.get("/programs", response_model=List[ProgramResponse])
async def list_programs(
    status: Optional[str] = None,
    language: Optional[str] = None,
    topic_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Program).options(joinedload(Program.topics), joinedload(Program.assets))
    
    if status:
        query = query.filter(Program.status == status)
    if language:
        query = query.filter(Program.language_primary == language)
    if topic_id:
        query = query.join(Program.topics).filter(Topic.id == topic_id)
    
    programs = query.order_by(desc(Program.created_at)).all()
    return [ProgramResponse.model_validate(p) for p in programs]

@api_router.get("/programs/{program_id}", response_model=ProgramResponse)
async def get_program(
    program_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    program = db.query(Program).options(
        joinedload(Program.topics),
        joinedload(Program.assets)
    ).filter(Program.id == program_id).first()
    
    if not program:
        raise HTTPException(status_code=404, detail="Program not found")
    
    return ProgramResponse.model_validate(program)

@api_router.patch("/programs/{program_id}", response_model=ProgramResponse, dependencies=[Depends(require_role('admin', 'editor'))])
async def update_program(
    program_id: str,
    program_data: ProgramUpdate,
    db: Session = Depends(get_db)
):
    program = db.query(Program).filter(Program.id == program_id).first()
    if not program:
        raise HTTPException(status_code=404, detail="Program not found")
    
    # Update fields
    if program_data.title is not None:
        program.title = program_data.title
    if program_data.description is not None:
        program.description = program_data.description
    if program_data.language_primary is not None:
        program.language_primary = program_data.language_primary
    if program_data.languages_available is not None:
        program.languages_available = program_data.languages_available
    if program_data.status is not None:
        program.status = program_data.status
    if program_data.topic_ids is not None:
        topics = db.query(Topic).filter(Topic.id.in_(program_data.topic_ids)).all()
        program.topics = topics
    
    program.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(program)
    return ProgramResponse.model_validate(program)

@api_router.delete("/programs/{program_id}", dependencies=[Depends(require_role('admin', 'editor'))])
async def delete_program(program_id: str, db: Session = Depends(get_db)):
    program = db.query(Program).filter(Program.id == program_id).first()
    if not program:
        raise HTTPException(status_code=404, detail="Program not found")
    
    db.delete(program)
    db.commit()
    return {"message": "Program deleted successfully"}

# ==================== PROGRAM ASSETS ENDPOINTS ====================

@api_router.post("/programs/{program_id}/assets", response_model=ProgramAssetResponse, dependencies=[Depends(require_role('admin', 'editor'))])
async def create_program_asset(
    program_id: str,
    asset_data: ProgramAssetCreate,
    db: Session = Depends(get_db)
):
    program = db.query(Program).filter(Program.id == program_id).first()
    if not program:
        raise HTTPException(status_code=404, detail="Program not found")
    
    asset = ProgramAsset(
        program_id=program_id,
        language=asset_data.language,
        variant=asset_data.variant,
        url=asset_data.url,
        asset_type=asset_data.asset_type
    )
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return ProgramAssetResponse.model_validate(asset)

@api_router.delete("/programs/{program_id}/assets/{asset_id}", dependencies=[Depends(require_role('admin', 'editor'))])
async def delete_program_asset(program_id: str, asset_id: str, db: Session = Depends(get_db)):
    asset = db.query(ProgramAsset).filter(
        and_(ProgramAsset.id == asset_id, ProgramAsset.program_id == program_id)
    ).first()
    
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    
    db.delete(asset)
    db.commit()
    return {"message": "Asset deleted successfully"}

# ==================== TERMS ENDPOINTS ====================

@api_router.post("/terms", response_model=TermResponse, dependencies=[Depends(require_role('admin', 'editor'))])
async def create_term(term_data: TermCreate, db: Session = Depends(get_db)):
    # Check if program exists
    program = db.query(Program).filter(Program.id == term_data.program_id).first()
    if not program:
        raise HTTPException(status_code=404, detail="Program not found")
    
    # Check for duplicate term_number
    existing = db.query(Term).filter(
        and_(Term.program_id == term_data.program_id, Term.term_number == term_data.term_number)
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Term number already exists for this program")
    
    term = Term(
        program_id=term_data.program_id,
        term_number=term_data.term_number,
        title=term_data.title
    )
    db.add(term)
    db.commit()
    db.refresh(term)
    return TermResponse.model_validate(term)

@api_router.get("/programs/{program_id}/terms", response_model=List[TermResponse])
async def list_terms(
    program_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    terms = db.query(Term).filter(Term.program_id == program_id).order_by(Term.term_number).all()
    return [TermResponse.model_validate(t) for t in terms]

@api_router.patch("/terms/{term_id}", response_model=TermResponse, dependencies=[Depends(require_role('admin', 'editor'))])
async def update_term(term_id: str, term_data: TermUpdate, db: Session = Depends(get_db)):
    term = db.query(Term).filter(Term.id == term_id).first()
    if not term:
        raise HTTPException(status_code=404, detail="Term not found")
    
    if term_data.title is not None:
        term.title = term_data.title
    
    db.commit()
    db.refresh(term)
    return TermResponse.model_validate(term)

# ==================== LESSONS ENDPOINTS ====================

@api_router.post("/lessons", response_model=LessonResponse, dependencies=[Depends(require_role('admin', 'editor'))])
async def create_lesson(lesson_data: LessonCreate, db: Session = Depends(get_db)):
    # Check if term exists
    term = db.query(Term).filter(Term.id == lesson_data.term_id).first()
    if not term:
        raise HTTPException(status_code=404, detail="Term not found")
    
    # Check for duplicate lesson_number
    existing = db.query(Lesson).filter(
        and_(Lesson.term_id == lesson_data.term_id, Lesson.lesson_number == lesson_data.lesson_number)
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Lesson number already exists for this term")
    
    lesson = Lesson(
        term_id=lesson_data.term_id,
        lesson_number=lesson_data.lesson_number,
        title=lesson_data.title,
        content_type=lesson_data.content_type,
        duration_ms=lesson_data.duration_ms,
        is_paid=lesson_data.is_paid,
        content_language_primary=lesson_data.content_language_primary,
        content_languages_available=lesson_data.content_languages_available,
        content_urls_by_language=lesson_data.content_urls_by_language,
        subtitle_languages=lesson_data.subtitle_languages,
        subtitle_urls_by_language=lesson_data.subtitle_urls_by_language,
        status='draft'
    )
    db.add(lesson)
    db.commit()
    db.refresh(lesson)
    return LessonResponse.model_validate(lesson)

@api_router.get("/terms/{term_id}/lessons", response_model=List[LessonResponse])
async def list_lessons(
    term_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    lessons = db.query(Lesson).options(joinedload(Lesson.assets)).filter(
        Lesson.term_id == term_id
    ).order_by(Lesson.lesson_number).all()
    return [LessonResponse.model_validate(l) for l in lessons]

@api_router.get("/lessons/{lesson_id}", response_model=LessonResponse)
async def get_lesson(
    lesson_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    lesson = db.query(Lesson).options(joinedload(Lesson.assets)).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")
    
    return LessonResponse.model_validate(lesson)

@api_router.patch("/lessons/{lesson_id}", response_model=LessonResponse, dependencies=[Depends(require_role('admin', 'editor'))])
async def update_lesson(lesson_id: str, lesson_data: LessonUpdate, db: Session = Depends(get_db)):
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")
    
    # Update fields
    if lesson_data.title is not None:
        lesson.title = lesson_data.title
    if lesson_data.content_type is not None:
        lesson.content_type = lesson_data.content_type
    if lesson_data.duration_ms is not None:
        lesson.duration_ms = lesson_data.duration_ms
    if lesson_data.is_paid is not None:
        lesson.is_paid = lesson_data.is_paid
    if lesson_data.content_language_primary is not None:
        lesson.content_language_primary = lesson_data.content_language_primary
    if lesson_data.content_languages_available is not None:
        lesson.content_languages_available = lesson_data.content_languages_available
    if lesson_data.content_urls_by_language is not None:
        lesson.content_urls_by_language = lesson_data.content_urls_by_language
    if lesson_data.subtitle_languages is not None:
        lesson.subtitle_languages = lesson_data.subtitle_languages
    if lesson_data.subtitle_urls_by_language is not None:
        lesson.subtitle_urls_by_language = lesson_data.subtitle_urls_by_language
    if lesson_data.status is not None:
        lesson.status = lesson_data.status
    if lesson_data.publish_at is not None:
        lesson.publish_at = lesson_data.publish_at
    
    lesson.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(lesson)
    return LessonResponse.model_validate(lesson)

@api_router.post("/lessons/{lesson_id}/publish", response_model=LessonResponse, dependencies=[Depends(require_role('admin', 'editor'))])
async def publish_lesson(lesson_id: str, db: Session = Depends(get_db)):
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")
    
    lesson.status = 'published'
    lesson.published_at = datetime.now(timezone.utc)
    
    # Auto-publish parent program if not published
    term = db.query(Term).filter(Term.id == lesson.term_id).first()
    if term:
        program = db.query(Program).filter(Program.id == term.program_id).first()
        if program and program.status != 'published':
            program.status = 'published'
            program.published_at = datetime.now(timezone.utc)
    
    db.commit()
    db.refresh(lesson)
    return LessonResponse.model_validate(lesson)

@api_router.post("/lessons/{lesson_id}/schedule", response_model=LessonResponse, dependencies=[Depends(require_role('admin', 'editor'))])
async def schedule_lesson(
    lesson_id: str,
    publish_at: datetime,
    db: Session = Depends(get_db)
):
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")
    
    lesson.status = 'scheduled'
    lesson.publish_at = publish_at
    
    db.commit()
    db.refresh(lesson)
    return LessonResponse.model_validate(lesson)

@api_router.post("/lessons/{lesson_id}/archive", response_model=LessonResponse, dependencies=[Depends(require_role('admin', 'editor'))])
async def archive_lesson(lesson_id: str, db: Session = Depends(get_db)):
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")
    
    lesson.status = 'archived'
    db.commit()
    db.refresh(lesson)
    return LessonResponse.model_validate(lesson)

# ==================== LESSON ASSETS ENDPOINTS ====================

@api_router.post("/lessons/{lesson_id}/assets", response_model=LessonAssetResponse, dependencies=[Depends(require_role('admin', 'editor'))])
async def create_lesson_asset(
    lesson_id: str,
    asset_data: LessonAssetCreate,
    db: Session = Depends(get_db)
):
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")
    
    asset = LessonAsset(
        lesson_id=lesson_id,
        language=asset_data.language,
        variant=asset_data.variant,
        url=asset_data.url,
        asset_type=asset_data.asset_type
    )
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return LessonAssetResponse.model_validate(asset)

@api_router.delete("/lessons/{lesson_id}/assets/{asset_id}", dependencies=[Depends(require_role('admin', 'editor'))])
async def delete_lesson_asset(lesson_id: str, asset_id: str, db: Session = Depends(get_db)):
    asset = db.query(LessonAsset).filter(
        and_(LessonAsset.id == asset_id, LessonAsset.lesson_id == lesson_id)
    ).first()
    
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    
    db.delete(asset)
    db.commit()
    return {"message": "Asset deleted successfully"}

# ==================== PUBLIC CATALOG API ====================

@api_router.get("/catalog/programs", response_model=List[CatalogProgramResponse])
async def catalog_list_programs(
    language: Optional[str] = None,
    topic_id: Optional[str] = None,
    limit: int = Query(default=20, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db)
):
    query = db.query(Program).options(
        joinedload(Program.topics),
        joinedload(Program.assets)
    ).filter(Program.status == 'published')
    
    if language:
        query = query.filter(Program.language_primary == language)
    if topic_id:
        query = query.join(Program.topics).filter(Topic.id == topic_id)
    
    programs = query.order_by(desc(Program.published_at)).limit(limit).offset(offset).all()
    return [CatalogProgramResponse.model_validate(p) for p in programs]

@api_router.get("/catalog/programs/{program_id}", response_model=CatalogProgramResponse)
async def catalog_get_program(program_id: str, db: Session = Depends(get_db)):
    program = db.query(Program).options(
        joinedload(Program.topics),
        joinedload(Program.assets)
    ).filter(
        and_(Program.id == program_id, Program.status == 'published')
    ).first()
    
    if not program:
        raise HTTPException(status_code=404, detail="Program not found")
    
    return CatalogProgramResponse.model_validate(program)

@api_router.get("/catalog/lessons/{lesson_id}", response_model=CatalogLessonResponse)
async def catalog_get_lesson(lesson_id: str, db: Session = Depends(get_db)):
    lesson = db.query(Lesson).options(joinedload(Lesson.assets)).filter(
        and_(Lesson.id == lesson_id, Lesson.status == 'published')
    ).first()
    
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")
    
    return CatalogLessonResponse.model_validate(lesson)

# Include the router
app.include_router(api_router)
