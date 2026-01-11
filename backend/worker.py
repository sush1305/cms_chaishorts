import os
import time
import logging
from datetime import datetime, timezone
from sqlalchemy import select, and_
from sqlalchemy.orm import Session
from database import SessionLocal, engine
from models import Lesson, Program, Term

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def publish_scheduled_lessons():
    """Find and publish lessons that are scheduled and ready to be published"""
    db: Session = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        
        # Find lessons that are scheduled and ready to publish
        lessons_to_publish = db.query(Lesson).filter(
            and_(
                Lesson.status == 'scheduled',
                Lesson.publish_at <= now
            )
        ).with_for_update(skip_locked=True).all()
        
        if not lessons_to_publish:
            logger.info('No lessons ready for publishing')
            return
        
        logger.info(f'Found {len(lessons_to_publish)} lessons to publish')
        
        for lesson in lessons_to_publish:
            try:
                # Publish the lesson
                lesson.status = 'published'
                lesson.published_at = datetime.now(timezone.utc)
                
                # Get the term and program
                term = db.query(Term).filter(Term.id == lesson.term_id).first()
                if term:
                    program = db.query(Program).filter(Program.id == term.program_id).first()
                    
                    # Auto-publish parent program if it's not published yet and has at least one published lesson
                    if program and program.status != 'published':
                        published_lessons_count = db.query(Lesson).join(Term).filter(
                            and_(
                                Term.program_id == program.id,
                                Lesson.status == 'published'
                            )
                        ).count()
                        
                        if published_lessons_count >= 1:  # Including the current one
                            program.status = 'published'
                            program.published_at = datetime.now(timezone.utc)
                            logger.info(f'Auto-published program {program.id} - {program.title}')
                
                db.commit()
                logger.info(f'Published lesson {lesson.id} - {lesson.title}')
                
            except Exception as e:
                db.rollback()
                logger.error(f'Error publishing lesson {lesson.id}: {str(e)}')
                continue
        
    except Exception as e:
        logger.error(f'Error in publish_scheduled_lessons: {str(e)}')
        db.rollback()
    finally:
        db.close()

if __name__ == '__main__':
    logger.info('Starting publishing worker...')
    logger.info('Worker will check for scheduled lessons every 60 seconds')
    
    while True:
        try:
            publish_scheduled_lessons()
        except Exception as e:
            logger.error(f'Worker error: {str(e)}')
        
        time.sleep(60)  # Run every minute
