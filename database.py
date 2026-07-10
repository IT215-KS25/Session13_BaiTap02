from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase


DATABASE_URL = "mysql+pymysql://root:admin123456@localhost:3306/demo_ss12_db"

engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(
    autoflush = False,
    autocommit = False,
    bind = engine
)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    
    try:
        yield db
        
    finally:
        db.close()
        
        