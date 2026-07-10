from database import Base, engine
from sqlalchemy import String, Integer, Float
from sqlalchemy.orm import Mapped, mapped_column




class BoardingSlot(Base):
    __tablename__ = "boarding_slots"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True, autoincrement=True)
    slot_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    room_size: Mapped[str] = mapped_column(String(30), nullable=False)
    price_per_day: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="VACANT", nullable=False)
    
Base.metadata.create_all(engine)
