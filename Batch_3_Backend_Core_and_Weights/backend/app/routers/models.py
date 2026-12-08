from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import AIModelRecord, User
from app.schemas import AIModelOut
from app.auth import roles_allowed

router = APIRouter(prefix="/models", tags=["AI Model Registry"])

class ModelStatusUpdate(BaseModel):
    status: str

@router.get("", response_model=List[AIModelOut])
def list_models(db: Session = Depends(get_db)):
    """Retrieves all registered deep learning benchmark models."""
    return db.query(AIModelRecord).order_by(AIModelRecord.id.asc()).all()

@router.put("/{model_id}/status", response_model=AIModelOut)
def update_model_status(
    model_id: str,
    data: ModelStatusUpdate,
    user: User = Depends(roles_allowed("ADMIN")),
    db: Session = Depends(get_db)
):
    """Updates candidate or active deployment status for a model (Admin only)."""
    clean = str(model_id).strip()
    model = None
    if clean.isdigit():
        model = db.get(AIModelRecord, int(clean))
    if not model:
        model = db.query(AIModelRecord).filter(AIModelRecord.model_key == clean).first()
    if not model:
        raise HTTPException(status_code=404, detail="AI Model record not found")

    model.status = data.status
    db.commit()
    db.refresh(model)
    return model
