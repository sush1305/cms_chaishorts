from sqlalchemy import Column, String, Integer, Boolean, DateTime, Text, ForeignKey, Table, ARRAY, CheckConstraint, Index, UniqueConstraint, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
from datetime import datetime, timezone
import uuid
from database import Base

# Association table for many-to-many relationship between programs and topics
program_topics = Table(
    'program_topics',
    Base.metadata,
    Column('program_id', UUID(as_uuid=True), ForeignKey('programs.id', ondelete='CASCADE'), primary_key=True),
    Column('topic_id', UUID(as_uuid=True), ForeignKey('topics.id', ondelete='CASCADE'), primary_key=True),
    Index('idx_program_topics_program', 'program_id'),
    Index('idx_program_topics_topic', 'topic_id')
)

class User(Base):
    __tablename__ = 'users'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False, default='viewer')
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    
    __table_args__ = (
        CheckConstraint("role IN ('admin', 'editor', 'viewer')", name='check_user_role'),
    )

class Topic(Base):
    __tablename__ = 'topics'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), unique=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    
    programs = relationship('Program', secondary=program_topics, back_populates='topics')

class Program(Base):
    __tablename__ = 'programs'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(500), nullable=False)
    description = Column(Text)
    language_primary = Column(String(10), nullable=False)
    languages_available = Column(ARRAY(String(10)), nullable=False)
    status = Column(String(50), nullable=False, default='draft')
    published_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)
    
    topics = relationship('Topic', secondary=program_topics, back_populates='programs')
    terms = relationship('Term', back_populates='program', cascade='all, delete-orphan')
    assets = relationship('ProgramAsset', back_populates='program', cascade='all, delete-orphan')
    
    __table_args__ = (
        CheckConstraint("status IN ('draft', 'published', 'archived')", name='check_program_status'),
        CheckConstraint("language_primary = ANY(languages_available)", name='check_program_language_primary_in_available'),
        CheckConstraint("(status = 'published' AND published_at IS NOT NULL) OR status != 'published'", name='check_program_published_has_timestamp'),
        Index('idx_programs_status_language_published', 'status', 'language_primary', 'published_at'),
    )

class ProgramAsset(Base):
    __tablename__ = 'program_assets'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    program_id = Column(UUID(as_uuid=True), ForeignKey('programs.id', ondelete='CASCADE'), nullable=False)
    language = Column(String(10), nullable=False)
    variant = Column(String(50), nullable=False)
    url = Column(String(1000), nullable=False)
    asset_type = Column(String(50), nullable=False, default='poster')
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    
    program = relationship('Program', back_populates='assets')
    
    __table_args__ = (
        UniqueConstraint('program_id', 'language', 'variant', 'asset_type', name='uq_program_asset'),
        CheckConstraint("variant IN ('portrait', 'landscape', 'square', 'banner')", name='check_program_asset_variant'),
        Index('idx_program_assets_program', 'program_id'),
    )

class Term(Base):
    __tablename__ = 'terms'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    program_id = Column(UUID(as_uuid=True), ForeignKey('programs.id', ondelete='CASCADE'), nullable=False)
    term_number = Column(Integer, nullable=False)
    title = Column(String(500), nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    
    program = relationship('Program', back_populates='terms')
    lessons = relationship('Lesson', back_populates='term', cascade='all, delete-orphan')
    
    __table_args__ = (
        UniqueConstraint('program_id', 'term_number', name='uq_program_term_number'),
        Index('idx_terms_program', 'program_id'),
    )

class Lesson(Base):
    __tablename__ = 'lessons'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    term_id = Column(UUID(as_uuid=True), ForeignKey('terms.id', ondelete='CASCADE'), nullable=False)
    lesson_number = Column(Integer, nullable=False)
    title = Column(String(500), nullable=False)
    content_type = Column(String(50), nullable=False)
    duration_ms = Column(Integer, nullable=True)
    is_paid = Column(Boolean, nullable=False, default=False)
    content_language_primary = Column(String(10), nullable=False)
    content_languages_available = Column(ARRAY(String(10)), nullable=False)
    content_urls_by_language = Column(JSONB, nullable=False, default=dict)
    subtitle_languages = Column(ARRAY(String(10)), nullable=True)
    subtitle_urls_by_language = Column(JSONB, nullable=True)
    status = Column(String(50), nullable=False, default='draft')
    publish_at = Column(DateTime(timezone=True), nullable=True)
    published_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)
    
    term = relationship('Term', back_populates='lessons')
    assets = relationship('LessonAsset', back_populates='lesson', cascade='all, delete-orphan')
    
    __table_args__ = (
        UniqueConstraint('term_id', 'lesson_number', name='uq_term_lesson_number'),
        CheckConstraint("content_type IN ('video', 'article')", name='check_lesson_content_type'),
        CheckConstraint("status IN ('draft', 'scheduled', 'published', 'archived')", name='check_lesson_status'),
        CheckConstraint("(content_type = 'video' AND duration_ms IS NOT NULL) OR content_type != 'video'", name='check_lesson_video_has_duration'),
        CheckConstraint("content_language_primary = ANY(content_languages_available)", name='check_lesson_language_primary_in_available'),
        CheckConstraint("(status = 'scheduled' AND publish_at IS NOT NULL) OR status != 'scheduled'", name='check_lesson_scheduled_has_publish_at'),
        CheckConstraint("(status = 'published' AND published_at IS NOT NULL) OR status != 'published'", name='check_lesson_published_has_timestamp'),
        Index('idx_lessons_status_publish_at', 'status', 'publish_at'),
        Index('idx_lessons_term_number', 'term_id', 'lesson_number'),
    )

class LessonAsset(Base):
    __tablename__ = 'lesson_assets'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lesson_id = Column(UUID(as_uuid=True), ForeignKey('lessons.id', ondelete='CASCADE'), nullable=False)
    language = Column(String(10), nullable=False)
    variant = Column(String(50), nullable=False)
    url = Column(String(1000), nullable=False)
    asset_type = Column(String(50), nullable=False, default='thumbnail')
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    
    lesson = relationship('Lesson', back_populates='assets')
    
    __table_args__ = (
        UniqueConstraint('lesson_id', 'language', 'variant', 'asset_type', name='uq_lesson_asset'),
        CheckConstraint("variant IN ('portrait', 'landscape', 'square', 'banner')", name='check_lesson_asset_variant'),
        Index('idx_lesson_assets_lesson', 'lesson_id'),
    )
