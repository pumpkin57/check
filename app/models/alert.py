from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class AlertRule(Base):
    """告警规则表"""
    __tablename__ = "alert_rules"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    resource_type = Column(String(50))
    metric_name = Column(String(100))
    operator = Column(String(10))  # >/</>=/<=/==/!=
    threshold = Column(Float)  # 保留用于简单规则（向后兼容）
    level = Column(String(20))  # 保留用于简单规则（向后兼容）
    enabled = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    # 关系：一个规则可以有多个阈值级别
    thresholds = relationship("AlertThreshold", back_populates="rule", cascade="all, delete-orphan")


class AlertThreshold(Base):
    """告警阈值配置表 - 支持同一规则多级别"""
    __tablename__ = "alert_thresholds"

    id = Column(Integer, primary_key=True, autoincrement=True)
    rule_id = Column(Integer, ForeignKey("alert_rules.id"), nullable=False)
    min_value = Column(Float, nullable=False)  # 最小阈值
    max_value = Column(Float)  # 最大阈值（null表示无上限）
    level = Column(String(20), nullable=False)  # warning/critical
    message_template = Column(String(200))  # 告警消息模板
    created_at = Column(DateTime, server_default=func.now())

    # 关系
    rule = relationship("AlertRule", back_populates="thresholds")


class Alert(Base):
    """告警记录表"""
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    result_id = Column(Integer, ForeignKey("inspection_results.id"))
    level = Column(String(20))
    content = Column(Text)
    created_at = Column(DateTime, server_default=func.now())

    # 关系
    result = relationship("InspectionResult", back_populates="alerts")