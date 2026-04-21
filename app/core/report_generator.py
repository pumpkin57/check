"""
报告生成器模块

负责生成巡检日报、周报等。
"""

import logging
from datetime import date, datetime
from typing import Optional, List
from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.models.inspection import Report, InspectionResult
from app.models.resource import Resource

logger = logging.getLogger(__name__)


class ReportGenerator:
    """报告生成器 - 单例模式"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def generate_daily_report(
        self,
        db: Session,
        system_id: Optional[int] = None,
        environment_id: Optional[int] = None,
        report_date: Optional[date] = None
    ) -> Report:
        """
        生成日报

        Args:
            db: 数据库会话
            system_id: 系统ID（可选，用于过滤）
            environment_id: 环境ID（可选，用于过滤）
            report_date: 报告日期（可选，默认今天）

        Returns:
            Report: 生成的报告
        """
        if report_date is None:
            report_date = date.today()

        # 查询指定日期的巡检结果
        query = db.query(InspectionResult).filter(
            InspectionResult.executed_at >= datetime.combine(report_date, datetime.min.time()),
            InspectionResult.executed_at <= datetime.combine(report_date, datetime.max.time())
        )

        # 关联资源表进行过滤
        if system_id is not None or environment_id is not None:
            query = query.join(Resource, InspectionResult.resource_id == Resource.id)
            if system_id is not None:
                query = query.filter(Resource.system_id == system_id)
            if environment_id is not None:
                query = query.filter(Resource.environment_id == environment_id)

        results = query.all()

        # 计算统计摘要
        summary = self._calculate_summary(results)

        # 按资源类型分组
        content = self._group_results_by_resource_type(db, results)

        # 生成报告标题
        title = self._generate_title(report_date, system_id, environment_id, db)

        # 创建报告记录
        report = Report(
            title=title,
            system_id=system_id,
            environment_id=environment_id,
            date=report_date,
            summary=summary,
            content=content,
        )

        db.add(report)
        db.commit()
        db.refresh(report)

        logger.info(f"生成报告成功: {report.title}, ID: {report.id}")
        return report

    def _calculate_summary(self, results: List[InspectionResult]) -> dict:
        """
        计算统计摘要

        Args:
            results: 巡检结果列表

        Returns:
            dict: 包含统计摘要的字典
        """
        total = len(results)
        normal_count = 0
        warning_count = 0
        critical_count = 0

        for result in results:
            status = result.status or "normal"
            if status == "normal":
                normal_count += 1
            elif status == "warning":
                warning_count += 1
            elif status == "critical":
                critical_count += 1
            else:
                # 未知状态视为正常
                normal_count += 1

        health_score = self._calculate_health_score(
            total, normal_count, warning_count, critical_count
        )

        return {
            "total_resources": total,
            "normal": normal_count,
            "warning": warning_count,
            "critical": critical_count,
            "health_score": health_score,
        }

    def _calculate_health_score(
        self,
        total: int,
        normal_count: int,
        warning_count: int,
        critical_count: int
    ) -> float:
        """
        计算健康度评分

        算法：normal=100分, warning=50分, critical=0分，加权平均

        Args:
            total: 总数
            normal_count: 正常数量
            warning_count: 警告数量
            critical_count: 严重数量

        Returns:
            float: 健康度评分 (0-100)
        """
        if total == 0:
            return 100.0  # 没有资源时默认健康

        score = (
            normal_count * 100 +
            warning_count * 50 +
            critical_count * 0
        ) / total

        return round(score, 2)

    def _group_results_by_resource_type(
        self,
        db: Session,
        results: List[InspectionResult]
    ) -> dict:
        """
        按资源类型分组整理结果

        Args:
            db: 数据库会话
            results: 巡检结果列表

        Returns:
            dict: 按资源类型分组的内容
        """
        content = {
            "hosts": [],
            "databases": [],
            "middleware": [],
            "certificates": [],
            "storage": [],
        }

        # 获取所有涉及的资源ID
        resource_ids = list(set(r.resource_id for r in results if r.resource_id))
        if not resource_ids:
            return content

        # 批量查询资源信息
        resources = db.query(Resource).filter(Resource.id.in_(resource_ids)).all()
        resource_map = {r.id: r for r in resources}

        # 按类型分组
        type_mapping = {
            "host": "hosts",
            "database": "databases",
            "middleware": "middleware",
            "certificate": "certificates",
            "storage": "storage",
        }

        for result in results:
            resource = resource_map.get(result.resource_id)
            if not resource:
                continue

            detail = {
                "resource_id": result.resource_id,
                "resource_name": resource.name,
                "status": result.status or "normal",
                "metrics": result.metrics,
                "message": result.message,
            }

            resource_type = resource.type or "host"
            category = type_mapping.get(resource_type, "hosts")
            content[category].append(detail)

        return content

    def _generate_title(
        self,
        report_date: date,
        system_id: Optional[int],
        environment_id: Optional[int],
        db: Session
    ) -> str:
        """
        生成报告标题

        Args:
            report_date: 报告日期
            system_id: 系统ID
            environment_id: 环境ID
            db: 数据库会话

        Returns:
            str: 报告标题
        """
        from app.models.system import System, Environment

        title_parts = ["巡检日报", report_date.strftime("%Y-%m-%d")]

        if system_id is not None:
            system = db.query(System).filter(System.id == system_id).first()
            if system:
                title_parts.insert(1, f"[{system.name}]")

        if environment_id is not None:
            environment = db.query(Environment).filter(Environment.id == environment_id).first()
            if environment:
                title_parts.insert(-1, f"({environment.name})")

        return " ".join(title_parts)

    def get_report(self, db: Session, report_id: int) -> Optional[Report]:
        """
        获取报告详情

        Args:
            db: 数据库会话
            report_id: 报告ID

        Returns:
            Optional[Report]: 报告对象或None
        """
        return db.query(Report).filter(Report.id == report_id).first()

    def list_reports(
        self,
        db: Session,
        report_date: Optional[date] = None,
        system_id: Optional[int] = None,
        environment_id: Optional[int] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[Report]:
        """
        列出报告

        Args:
            db: 数据库会话
            report_date: 过滤日期
            system_id: 过滤系统ID
            environment_id: 过滤环境ID
            skip: 跳过数量
            limit: 返回数量限制

        Returns:
            List[Report]: 报告列表
        """
        query = db.query(Report)

        if report_date is not None:
            query = query.filter(Report.date == report_date)
        if system_id is not None:
            query = query.filter(Report.system_id == system_id)
        if environment_id is not None:
            query = query.filter(Report.environment_id == environment_id)

        return query.order_by(Report.created_at.desc()).offset(skip).limit(limit).all()


# 全局单例实例
_report_generator: Optional[ReportGenerator] = None


def get_report_generator() -> ReportGenerator:
    """获取全局报告生成器实例"""
    global _report_generator
    if _report_generator is None:
        _report_generator = ReportGenerator()
    return _report_generator