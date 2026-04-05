from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models.alert import AlertRule

router = APIRouter()


@router.get("/rules/")
def list_alert_rules(db: Session = Depends(get_db)):
    """列出告警规则"""
    rules = db.query(AlertRule).all()
    return rules


@router.post("/rules/")
def create_alert_rule(rule_data: dict, db: Session = Depends(get_db)):
    """创建告警规则"""
    rule = AlertRule(**rule_data)
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule