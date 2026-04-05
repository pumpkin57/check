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
    threshold = Column(Float)
    level = Column(String(20))  # warning/critical
    enabled = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, server_default=func.now())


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