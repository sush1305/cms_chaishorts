from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict
from datetime import datetime
from uuid import UUID

# User Schemas
class UserCreate(BaseModel):
    email: str
    password: str
    role: str = 'viewer'

class UserLogin(BaseModel):
    email: str
    password: str

class UserResponse(BaseModel):
    id: UUID
    email: str
    role: str
    created_at: datetime

    class Config:
        from_attributes = True

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = 'bearer'
    user: UserResponse

# Topic Schemas
class TopicCreate(BaseModel):
    name: str

class TopicResponse(BaseModel):
    id: UUID
    name: str
    created_at: datetime

    class Config:
        from_attributes = True

# Asset Schemas
class ProgramAssetCreate(BaseModel):
    language: str
    variant: str
    url: str
    asset_type: str = 'poster'

class ProgramAssetResponse(BaseModel):
    id: UUID
    program_id: UUID
    language: str
    variant: str
    url: str
    asset_type: str
    created_at: datetime

    class Config:
        from_attributes = True

class LessonAssetCreate(BaseModel):
    language: str
    variant: str
    url: str
    asset_type: str = 'thumbnail'

class LessonAssetResponse(BaseModel):
    id: UUID
    lesson_id: UUID
    language: str
    variant: str
    url: str
    asset_type: str
    created_at: datetime

    class Config:
        from_attributes = True

# Program Schemas
class ProgramCreate(BaseModel):
    title: str
    description: Optional[str] = None
    language_primary: str
    languages_available: List[str]
    topic_ids: List[UUID] = []

    @field_validator('languages_available')
    def validate_languages(cls, v, info):
        if 'language_primary' in info.data and info.data['language_primary'] not in v:
            raise ValueError('language_primary must be in languages_available')
        return v

class ProgramUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    language_primary: Optional[str] = None
    languages_available: Optional[List[str]] = None
    topic_ids: Optional[List[UUID]] = None
    status: Optional[str] = None

class ProgramResponse(BaseModel):
    id: UUID
    title: str
    description: Optional[str]
    language_primary: str
    languages_available: List[str]
    status: str
    published_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    topics: List[TopicResponse] = []
    assets: List[ProgramAssetResponse] = []

    class Config:
        from_attributes = True

# Term Schemas
class TermCreate(BaseModel):
    program_id: UUID
    term_number: int
    title: str

class TermUpdate(BaseModel):
    title: Optional[str] = None

class TermResponse(BaseModel):
    id: UUID
    program_id: UUID
    term_number: int
    title: str
    created_at: datetime

    class Config:
        from_attributes = True

# Lesson Schemas
class LessonCreate(BaseModel):
    term_id: UUID
    lesson_number: int
    title: str
    content_type: str
    duration_ms: Optional[int] = None
    is_paid: bool = False
    content_language_primary: str
    content_languages_available: List[str]
    content_urls_by_language: Dict[str, str] = {}
    subtitle_languages: Optional[List[str]] = None
    subtitle_urls_by_language: Optional[Dict[str, str]] = None

    @field_validator('content_languages_available')
    def validate_languages(cls, v, info):
        if 'content_language_primary' in info.data and info.data['content_language_primary'] not in v:
            raise ValueError('content_language_primary must be in content_languages_available')
        return v

    @field_validator('duration_ms')
    def validate_duration(cls, v, info):
        if 'content_type' in info.data and info.data['content_type'] == 'video' and v is None:
            raise ValueError('duration_ms is required for video content')
        return v

class LessonUpdate(BaseModel):
    title: Optional[str] = None
    content_type: Optional[str] = None
    duration_ms: Optional[int] = None
    is_paid: Optional[bool] = None
    content_language_primary: Optional[str] = None
    content_languages_available: Optional[List[str]] = None
    content_urls_by_language: Optional[Dict[str, str]] = None
    subtitle_languages: Optional[List[str]] = None
    subtitle_urls_by_language: Optional[Dict[str, str]] = None
    status: Optional[str] = None
    publish_at: Optional[datetime] = None

class LessonResponse(BaseModel):
    id: UUID
    term_id: UUID
    lesson_number: int
    title: str
    content_type: str
    duration_ms: Optional[int]
    is_paid: bool
    content_language_primary: str
    content_languages_available: List[str]
    content_urls_by_language: Dict[str, str]
    subtitle_languages: Optional[List[str]]
    subtitle_urls_by_language: Optional[Dict[str, str]]
    status: str
    publish_at: Optional[datetime]
    published_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    assets: List[LessonAssetResponse] = []

    class Config:
        from_attributes = True

# Catalog Schemas (Public API)
class CatalogProgramResponse(BaseModel):
    id: UUID
    title: str
    description: Optional[str]
    language_primary: str
    languages_available: List[str]
    published_at: datetime
    topics: List[TopicResponse] = []
    assets: List[ProgramAssetResponse] = []

    class Config:
        from_attributes = True

class CatalogLessonResponse(BaseModel):
    id: UUID
    term_id: UUID
    lesson_number: int
    title: str
    content_type: str
    duration_ms: Optional[int]
    is_paid: bool
    content_language_primary: str
    content_languages_available: List[str]
    content_urls_by_language: Dict[str, str]
    subtitle_languages: Optional[List[str]]
    subtitle_urls_by_language: Optional[Dict[str, str]]
    published_at: datetime
    assets: List[LessonAssetResponse] = []

    class Config:
        from_attributes = True

# Pagination
class PaginatedResponse(BaseModel):
    items: List
    total: int
    page: int
    page_size: int
    has_next: bool
