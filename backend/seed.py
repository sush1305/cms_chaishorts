import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from database import SessionLocal, engine, Base
from models import User, Program, Term, Lesson, Topic, ProgramAsset, LessonAsset
from auth import hash_password
from datetime import datetime, timezone, timedelta
import uuid

# Create tables
Base.metadata.create_all(bind=engine)

def seed_data():
    db = SessionLocal()
    try:
        print("Starting seed...")
        
        # Create admin user
        admin = User(
            email="admin@cms.com",
            password_hash=hash_password("admin123"),
            role="admin"
        )
        db.add(admin)
        
        # Create editor user
        editor = User(
            email="editor@cms.com",
            password_hash=hash_password("editor123"),
            role="editor"
        )
        db.add(editor)
        
        # Create viewer user
        viewer = User(
            email="viewer@cms.com",
            password_hash=hash_password("viewer123"),
            role="viewer"
        )
        db.add(viewer)
        
        db.commit()
        print("✓ Created users")
        
        # Create topics
        topic1 = Topic(name="Programming")
        topic2 = Topic(name="Data Science")
        topic3 = Topic(name="Web Development")
        topic4 = Topic(name="Mobile Development")
        db.add_all([topic1, topic2, topic3, topic4])
        db.commit()
        print("✓ Created topics")
        
        # Create Program 1: Python Fundamentals
        program1 = Program(
            title="Python Fundamentals Course",
            description="Learn Python programming from basics to advanced concepts. This comprehensive course covers everything you need to start your programming journey.",
            language_primary="en",
            languages_available=["en", "es", "fr"],
            status="published",
            published_at=datetime.now(timezone.utc)
        )
        program1.topics = [topic1, topic2]
        db.add(program1)
        db.commit()
        db.refresh(program1)
        
        # Add program assets
        p1_asset1 = ProgramAsset(
            program_id=program1.id,
            language="en",
            variant="portrait",
            url="/uploads/python-portrait-en.jpg",
            asset_type="poster"
        )
        p1_asset2 = ProgramAsset(
            program_id=program1.id,
            language="en",
            variant="landscape",
            url="/uploads/python-landscape-en.jpg",
            asset_type="poster"
        )
        p1_asset3 = ProgramAsset(
            program_id=program1.id,
            language="es",
            variant="portrait",
            url="/uploads/python-portrait-es.jpg",
            asset_type="poster"
        )
        p1_asset4 = ProgramAsset(
            program_id=program1.id,
            language="es",
            variant="landscape",
            url="/uploads/python-landscape-es.jpg",
            asset_type="poster"
        )
        db.add_all([p1_asset1, p1_asset2, p1_asset3, p1_asset4])
        
        # Create Program 2: JavaScript Mastery
        program2 = Program(
            title="JavaScript Mastery",
            description="Master modern JavaScript and build powerful web applications. Covers ES6+, async programming, and modern frameworks.",
            language_primary="en",
            languages_available=["en", "de"],
            status="published",
            published_at=datetime.now(timezone.utc)
        )
        program2.topics = [topic1, topic3]
        db.add(program2)
        db.commit()
        db.refresh(program2)
        
        # Add program 2 assets
        p2_asset1 = ProgramAsset(
            program_id=program2.id,
            language="en",
            variant="portrait",
            url="/uploads/js-portrait-en.jpg",
            asset_type="poster"
        )
        p2_asset2 = ProgramAsset(
            program_id=program2.id,
            language="en",
            variant="landscape",
            url="/uploads/js-landscape-en.jpg",
            asset_type="poster"
        )
        db.add_all([p2_asset1, p2_asset2])
        
        print("✓ Created programs")
        
        # Create Terms for Program 1
        term1_1 = Term(
            program_id=program1.id,
            term_number=1,
            title="Introduction to Python"
        )
        term1_2 = Term(
            program_id=program1.id,
            term_number=2,
            title="Advanced Python Concepts"
        )
        db.add_all([term1_1, term1_2])
        
        # Create Terms for Program 2
        term2_1 = Term(
            program_id=program2.id,
            term_number=1,
            title="JavaScript Basics"
        )
        term2_2 = Term(
            program_id=program2.id,
            term_number=2,
            title="Async JavaScript"
        )
        db.add_all([term2_1, term2_2])
        db.commit()
        db.refresh(term1_1)
        db.refresh(term1_2)
        db.refresh(term2_1)
        db.refresh(term2_2)
        
        print("✓ Created terms")
        
        # Create Lessons for Program 1, Term 1
        lesson1_1_1 = Lesson(
            term_id=term1_1.id,
            lesson_number=1,
            title="Getting Started with Python",
            content_type="video",
            duration_ms=600000,  # 10 minutes
            is_paid=False,
            content_language_primary="en",
            content_languages_available=["en", "es"],
            content_urls_by_language={
                "en": "https://example.com/python-intro-en.mp4",
                "es": "https://example.com/python-intro-es.mp4"
            },
            subtitle_languages=["en", "es", "fr"],
            subtitle_urls_by_language={
                "en": "https://example.com/python-intro-en.vtt",
                "es": "https://example.com/python-intro-es.vtt",
                "fr": "https://example.com/python-intro-fr.vtt"
            },
            status="published",
            published_at=datetime.now(timezone.utc)
        )
        
        lesson1_1_2 = Lesson(
            term_id=term1_1.id,
            lesson_number=2,
            title="Variables and Data Types",
            content_type="video",
            duration_ms=900000,  # 15 minutes
            is_paid=False,
            content_language_primary="en",
            content_languages_available=["en", "es"],
            content_urls_by_language={
                "en": "https://example.com/variables-en.mp4",
                "es": "https://example.com/variables-es.mp4"
            },
            subtitle_languages=["en", "es"],
            subtitle_urls_by_language={
                "en": "https://example.com/variables-en.vtt",
                "es": "https://example.com/variables-es.vtt"
            },
            status="published",
            published_at=datetime.now(timezone.utc)
        )
        
        lesson1_1_3 = Lesson(
            term_id=term1_1.id,
            lesson_number=3,
            title="Control Flow and Loops",
            content_type="article",
            is_paid=True,
            content_language_primary="en",
            content_languages_available=["en", "es"],
            content_urls_by_language={
                "en": "https://example.com/control-flow-en",
                "es": "https://example.com/control-flow-es"
            },
            status="published",
            published_at=datetime.now(timezone.utc)
        )
        
        db.add_all([lesson1_1_1, lesson1_1_2, lesson1_1_3])
        
        # Create a SCHEDULED lesson that will publish in 2 minutes
        scheduled_time = datetime.now(timezone.utc) + timedelta(minutes=2)
        lesson1_2_1 = Lesson(
            term_id=term1_2.id,
            lesson_number=1,
            title="Object-Oriented Programming",
            content_type="video",
            duration_ms=1200000,  # 20 minutes
            is_paid=True,
            content_language_primary="en",
            content_languages_available=["en", "es"],
            content_urls_by_language={
                "en": "https://example.com/oop-en.mp4",
                "es": "https://example.com/oop-es.mp4"
            },
            subtitle_languages=["en"],
            subtitle_urls_by_language={
                "en": "https://example.com/oop-en.vtt"
            },
            status="scheduled",
            publish_at=scheduled_time
        )
        db.add(lesson1_2_1)
        
        # Create Lessons for Program 2
        lesson2_1_1 = Lesson(
            term_id=term2_1.id,
            lesson_number=1,
            title="JavaScript Fundamentals",
            content_type="video",
            duration_ms=800000,
            is_paid=False,
            content_language_primary="en",
            content_languages_available=["en", "de"],
            content_urls_by_language={
                "en": "https://example.com/js-intro-en.mp4",
                "de": "https://example.com/js-intro-de.mp4"
            },
            subtitle_languages=["en", "de"],
            subtitle_urls_by_language={
                "en": "https://example.com/js-intro-en.vtt",
                "de": "https://example.com/js-intro-de.vtt"
            },
            status="published",
            published_at=datetime.now(timezone.utc)
        )
        
        lesson2_1_2 = Lesson(
            term_id=term2_1.id,
            lesson_number=2,
            title="ES6+ Features",
            content_type="article",
            is_paid=False,
            content_language_primary="en",
            content_languages_available=["en"],
            content_urls_by_language={
                "en": "https://example.com/es6-features"
            },
            status="published",
            published_at=datetime.now(timezone.utc)
        )
        
        lesson2_2_1 = Lesson(
            term_id=term2_2.id,
            lesson_number=1,
            title="Promises and Async/Await",
            content_type="video",
            duration_ms=1000000,
            is_paid=True,
            content_language_primary="en",
            content_languages_available=["en"],
            content_urls_by_language={
                "en": "https://example.com/async-en.mp4"
            },
            status="published",
            published_at=datetime.now(timezone.utc)
        )
        
        db.add_all([lesson2_1_1, lesson2_1_2, lesson2_2_1])
        db.commit()
        db.refresh(lesson1_1_1)
        db.refresh(lesson2_1_1)
        
        print("✓ Created lessons (including 1 scheduled for 2 minutes)")
        
        # Add lesson assets
        l1_asset1 = LessonAsset(
            lesson_id=lesson1_1_1.id,
            language="en",
            variant="portrait",
            url="/uploads/lesson1-portrait-en.jpg",
            asset_type="thumbnail"
        )
        l1_asset2 = LessonAsset(
            lesson_id=lesson1_1_1.id,
            language="en",
            variant="landscape",
            url="/uploads/lesson1-landscape-en.jpg",
            asset_type="thumbnail"
        )
        l2_asset1 = LessonAsset(
            lesson_id=lesson2_1_1.id,
            language="en",
            variant="portrait",
            url="/uploads/lesson2-portrait-en.jpg",
            asset_type="thumbnail"
        )
        l2_asset2 = LessonAsset(
            lesson_id=lesson2_1_1.id,
            language="en",
            variant="landscape",
            url="/uploads/lesson2-landscape-en.jpg",
            asset_type="thumbnail"
        )
        db.add_all([l1_asset1, l1_asset2, l2_asset1, l2_asset2])
        db.commit()
        
        print("✓ Created lesson assets")
        
        print("\n=== Seed Complete ===")
        print(f"Admin: admin@cms.com / admin123")
        print(f"Editor: editor@cms.com / editor123")
        print(f"Viewer: viewer@cms.com / viewer123")
        print(f"\nPrograms: 2")
        print(f"Terms: 4")
        print(f"Lessons: 7 (1 scheduled for {scheduled_time.strftime('%Y-%m-%d %H:%M:%S UTC')})")
        print(f"Topics: 4")
        
    except Exception as e:
        print(f"Error during seed: {str(e)}")
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    seed_data()
