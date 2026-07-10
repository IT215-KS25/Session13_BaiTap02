from fastapi import HTTPException
from sqlalchemy.orm import Session

from model import BoardingSlot


def create_boarding_slot(db: Session, payload: dict) -> BoardingSlot:
    existing = db.query(BoardingSlot).filter(BoardingSlot.slot_number == payload["slot_number"]).first()
    if existing:
        raise HTTPException(status_code=400, detail="Slot number already exists")

    new_slot = BoardingSlot(**payload)
    db.add(new_slot)
    try:
        db.commit()
        db.refresh(new_slot)
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Lỗi hệ thống khi thêm khoang lưu trú")

    return new_slot


def get_all_boarding_slots(db: Session) -> list[BoardingSlot]:
    return db.query(BoardingSlot).all()


def get_boarding_slot_by_id(db: Session, slot_id: int) -> BoardingSlot:
    slot = db.query(BoardingSlot).filter(BoardingSlot.id == slot_id).first()
    if not slot:
        raise HTTPException(status_code=404, detail="Boarding slot not found")
    return slot


def update_boarding_slot(db: Session, slot_id: int, update_data: dict) -> BoardingSlot:
    slot = get_boarding_slot_by_id(db, slot_id)

    # Nếu client đổi slot_number thì kiểm tra trùng với khoang khác
    if "slot_number" in update_data:
        duplicate = (
            db.query(BoardingSlot)
            .filter(BoardingSlot.slot_number == update_data["slot_number"], BoardingSlot.id != slot_id)
            .first()
        )
        if duplicate:
            raise HTTPException(status_code=400, detail="Slot number already exists")

    for field, value in update_data.items():
        setattr(slot, field, value)

    try:
        db.commit()
        db.refresh(slot)
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Lỗi hệ thống khi cập nhật khoang lưu trú")

    return slot


def delete_boarding_slot(db: Session, slot_id: int) -> None:
    slot = get_boarding_slot_by_id(db, slot_id)

    try:
        db.delete(slot)
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Lỗi hệ thống khi xóa khoang lưu trú")