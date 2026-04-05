from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models.inspection import Report

router = APIRouter()


@router.get("/")
def list_reports(db: Session = Depends(get_db)):
    """列出报告"""
    reports = db.query(Report).all()
    return reports