import http.client
from datetime import datetime, timezone
from typing import Any, Literal, Optional

from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import Base, engine, get_db
from boarding_services import BoardingSlot

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Pet Boarding Slots Management API")


# ==================== SCHEMAS ====================

class BoardingSlotBase(BaseModel):
    slot_number: str = Field(..., min_length=1, max_length=50, description="Mã số khoang chuồng, không được trùng")
    room_size: Literal["SMALL", "MEDIUM", "LARGE"]
    price_per_day: float = Field(..., gt=0, description="Đơn giá thuê mỗi ngày, phải > 0")
    status: Literal["VACANT", "OCCUPIED"] = "VACANT"


# Dùng khi tạo mới khoang lưu trú (POST)
class BoardingSlotCreate(BoardingSlotBase):
    pass


# Dùng khi cập nhật khoang lưu trú (PUT) - tất cả field đều optional để hỗ trợ exclude_unset
class BoardingSlotUpdate(BaseModel):
    slot_number: Optional[str] = Field(None, min_length=1, max_length=50)
    room_size: Optional[Literal["SMALL", "MEDIUM", "LARGE"]] = None
    price_per_day: Optional[float] = Field(None, gt=0)
    status: Optional[Literal["VACANT", "OCCUPIED"]] = None


# Dùng khi trả dữ liệu về cho client
class BoardingSlotResponse(BoardingSlotBase):
    id: int

    class Config:
        from_attributes = True


# ==================== RESPONSE ENVELOPE ====================

def build_envelope(
    status_code: int,
    message: str,
    data: Any = None,
    error: Optional[str] = None,
    path: str = "",
) -> dict:
    """Tạo response theo đúng 6 trường chuẩn của đề bài."""
    return {
        "statusCode": status_code,
        "message": message,
        "error": error,
        "data": data,
        "path": path,
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


# ==================== EXCEPTION HANDLERS ====================

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    # exc.detail là message cụ thể do mình raise ra (vd: "Boarding slot not found")
    # error là tên chuẩn của mã lỗi HTTP (vd: "Not Found")
    error_phrase = http.client.responses.get(exc.status_code, "Error")
    return JSONResponse(
        status_code=exc.status_code,
        content=build_envelope(
            status_code=exc.status_code,
            message=exc.detail,
            data=None,
            error=error_phrase,
            path=str(request.url.path),
        ),
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    # Lấy lỗi đầu tiên để thông báo cho gọn, dễ hiểu
    errors = exc.errors()
    if errors:
        first_error = errors[0]
        field = ".".join(str(x) for x in first_error.get("loc", []) if x != "body")
        message = f"{field}: {first_error.get('msg')}" if field else first_error.get("msg")
    else:
        message = "Dữ liệu đầu vào không hợp lệ"

    return JSONResponse(
        status_code=422,
        content=build_envelope(
            status_code=422,
            message=message,
            data=None,
            error="Validation Error",
            path=str(request.url.path),
        ),
    )


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    # Bắt các lỗi hệ thống không lường trước, tránh lộ stack trace ra ngoài
    return JSONResponse(
        status_code=500,
        content=build_envelope(
            status_code=500,
            message="Lỗi hệ thống, vui lòng thử lại sau",
            data=None,
            error="Internal Server Error",
            path=str(request.url.path),
        ),
    )


# ==================== ROUTES ====================

@app.post("/boarding-slots", status_code=201)
def create_boarding_slot(payload: BoardingSlotCreate, request: Request, db: Session = Depends(get_db)):
    new_slot = BoardingSlot.create_boarding_slot(db, payload.model_dump())
    return build_envelope(
        status_code=201,
        message="Thêm khoang lưu trú thành công",
        data=BoardingSlotResponse.model_validate(new_slot).model_dump(),
        path=str(request.url.path),
    )


@app.get("/boarding-slots", status_code=200)
def get_all_boarding_slots(request: Request, db: Session = Depends(get_db)):
    slots = BoardingSlot.get_all_boarding_slots(db)
    data = [BoardingSlotResponse.model_validate(slot).model_dump() for slot in slots]
    return build_envelope(
        status_code=200,
        message="Lấy danh sách thành công",
        data=data,
        path=str(request.url.path),
    )


@app.get("/boarding-slots/{slot_id}", status_code=200)
def get_boarding_slot(slot_id: int, request: Request, db: Session = Depends(get_db)):
    slot = BoardingSlot.get_boarding_slot_by_id(db, slot_id)
    return build_envelope(
        status_code=200,
        message="Lấy thông tin khoang lưu trú thành công",
        data=BoardingSlotResponse.model_validate(slot).model_dump(),
        path=str(request.url.path),
    )


@app.put("/boarding-slots/{slot_id}", status_code=200)
def update_boarding_slot(slot_id: int, payload: BoardingSlotUpdate, request: Request, db: Session = Depends(get_db)):
    updated_slot = BoardingSlot.update_boarding_slot(db, slot_id, payload.model_dump(exclude_unset=True))
    return build_envelope(
        status_code=200,
        message="Cập nhật khoang lưu trú thành công",
        data=BoardingSlotResponse.model_validate(updated_slot).model_dump(),
        path=str(request.url.path),
    )


@app.delete("/boarding-slots/{slot_id}", status_code=200)
def delete_boarding_slot(slot_id: int, request: Request, db: Session = Depends(get_db)):
    BoardingSlot.delete_boarding_slot(db, slot_id)
    return build_envelope(
        status_code=200,
        message="Xóa khoang lưu trú thành công",
        data=None,
        path=str(request.url.path),
    )