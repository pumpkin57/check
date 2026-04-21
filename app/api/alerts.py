from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.database import get_db
from app.models.alert import AlertRule, Alert, AlertThreshold
from app.schemas.alert import (
    AlertRuleCreate,
    AlertRuleUpdate,
    AlertRuleResponse,
    AlertResponse,
    AlertThresholdResponse
)

router = APIRouter()


# ============== 规则管理 ==============

@router.post("/rules/", response_model=AlertRuleResponse, status_code=201)
def create_alert_rule(rule: AlertRuleCreate, db: Session = Depends(get_db)):
    """创建告警规则"""
    rule_data = rule.model_dump(exclude={'thresholds'})
    db_rule = AlertRule(**rule_data)

    # 处理多级别阈值
    if rule.thresholds:
        for threshold_data in rule.thresholds:
            db_threshold = AlertThreshold(
                rule=db_rule,
                **threshold_data.model_dump()
            )
            db.add(db_threshold)

    db.add(db_rule)
    db.commit()
    db.refresh(db_rule)
    return db_rule


@router.get("/rules/", response_model=List[AlertRuleResponse])
def list_alert_rules(
    skip: int = Query(0, ge=0, description="跳过记录数"),
    limit: int = Query(100, ge=1, le=1000, description="返回记录数"),
    db: Session = Depends(get_db)
):
    """列出告警规则"""
    rules = db.query(AlertRule).offset(skip).limit(limit).all()
    return rules


@router.get("/rules/{rule_id}", response_model=AlertRuleResponse)
def get_alert_rule(rule_id: int, db: Session = Depends(get_db)):
    """获取单个告警规则"""
    rule = db.query(AlertRule).filter(AlertRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="告警规则不存在")
    return rule


@router.get("/rules/{rule_id}/thresholds", response_model=List[AlertThresholdResponse])
def get_rule_thresholds(rule_id: int, db: Session = Depends(get_db)):
    """获取规则的阈值列表"""
    rule = db.query(AlertRule).filter(AlertRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="告警规则不存在")
    return rule.thresholds


@router.put("/rules/{rule_id}", response_model=AlertRuleResponse)
def update_alert_rule(rule_id: int, rule: AlertRuleCreate, db: Session = Depends(get_db)):
    """完整更新告警规则"""
    db_rule = db.query(AlertRule).filter(AlertRule.id == rule_id).first()
    if not db_rule:
        raise HTTPException(status_code=404, detail="告警规则不存在")

    # 更新基本字段
    rule_data = rule.model_dump(exclude={'thresholds'})
    for key, value in rule_data.items():
        setattr(db_rule, key, value)

    # 更新阈值
    if rule.thresholds is not None:
        # 删除旧阈值
        db.query(AlertThreshold).filter(AlertThreshold.rule_id == rule_id).delete()
        # 添加新阈值
        for threshold_data in rule.thresholds:
            db_threshold = AlertThreshold(
                rule_id=rule_id,
                **threshold_data.model_dump()
            )
            db.add(db_threshold)

    db.commit()
    db.refresh(db_rule)
    return db_rule


@router.patch("/rules/{rule_id}", response_model=AlertRuleResponse)
def update_alert_rule_partial(rule_id: int, rule: AlertRuleUpdate, db: Session = Depends(get_db)):
    """部分更新告警规则"""
    db_rule = db.query(AlertRule).filter(AlertRule.id == rule_id).first()
    if not db_rule:
        raise HTTPException(status_code=404, detail="告警规则不存在")

    # 只更新提供的字段
    update_dict = rule.model_dump(exclude={'thresholds'}, exclude_unset=True)
    for key, value in update_dict.items():
        setattr(db_rule, key, value)

    # 更新阈值（如果提供）
    if rule.thresholds is not None:
        db.query(AlertThreshold).filter(AlertThreshold.rule_id == rule_id).delete()
        for threshold_data in rule.thresholds:
            db_threshold = AlertThreshold(
                rule_id=rule_id,
                **threshold_data.model_dump()
            )
            db.add(db_threshold)

    db.commit()
    db.refresh(db_rule)
    return db_rule


@router.delete("/rules/{rule_id}")
def delete_alert_rule(rule_id: int, db: Session = Depends(get_db)):
    """删除告警规则"""
    rule = db.query(AlertRule).filter(AlertRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="告警规则不存在")

    db.delete(rule)
    db.commit()
    return {"message": "告警规则已删除"}


# ============== 告警记录 ==============

@router.get("/", response_model=List[AlertResponse])
def list_alerts(
    skip: int = Query(0, ge=0, description="跳过记录数"),
    limit: int = Query(100, ge=1, le=1000, description="返回记录数"),
    level: Optional[str] = Query(None, pattern="^(warning|critical)$", description="告警级别过滤"),
    result_id: Optional[int] = Query(None, description="巡检结果ID过滤"),
    db: Session = Depends(get_db)
):
    """列出告警记录"""
    query = db.query(Alert)

    if level:
        query = query.filter(Alert.level == level)
    if result_id:
        query = query.filter(Alert.result_id == result_id)

    alerts = query.offset(skip).limit(limit).all()
    return alerts


@router.get("/{alert_id}", response_model=AlertResponse)
def get_alert(alert_id: int, db: Session = Depends(get_db)):
    """获取单个告警记录"""
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="告警记录不存在")
    return alert