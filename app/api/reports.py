"""报告 API 路由"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import date

from app.database import get_db
from app.models.inspection import Report
from app.schemas.report import (
    ReportGenerateRequest,
    ReportResponse,
)
from app.core.report_generator import get_report_generator

router = APIRouter()


@router.post("/generate", response_model=ReportResponse, status_code=201)
def generate_report(
    request: ReportGenerateRequest,
    db: Session = Depends(get_db)
):
    """
    生成巡检报告

    - **system_id**: 系统ID（可选），指定后仅统计该系统的资源
    - **environment_id**: 环境ID（可选），指定后仅统计该环境的资源
    - **date**: 报告日期（可选），默认今天
    """
    generator = get_report_generator()

    # 检查是否已存在相同条件的报告
    existing_report = db.query(Report).filter(
        Report.date == (request.date or date.today()),
        Report.system_id == request.system_id,
        Report.environment_id == request.environment_id
    ).first()

    if existing_report:
        raise HTTPException(
            status_code=400,
            detail="该日期和条件的报告已存在，请勿重复生成"
        )

    try:
        report = generator.generate_daily_report(
            db=db,
            system_id=request.system_id,
            environment_id=request.environment_id,
            report_date=request.date
        )
        return report
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成报告失败: {str(e)}")


@router.get("/", response_model=List[ReportResponse])
def list_reports(
    date_filter: Optional[date] = Query(None, alias="date", description="按日期过滤"),
    system_id: Optional[int] = Query(None, description="按系统ID过滤"),
    environment_id: Optional[int] = Query(None, description="按环境ID过滤"),
    skip: int = Query(0, ge=0, description="跳过数量"),
    limit: int = Query(100, ge=1, le=1000, description="返回数量限制"),
    db: Session = Depends(get_db)
):
    """
    列出报告

    - **date**: 按日期过滤
    - **system_id**: 按系统ID过滤
    - **environment_id**: 按环境ID过滤
    - **skip**: 分页偏移量
    - **limit**: 返回数量限制
    """
    generator = get_report_generator()
    reports = generator.list_reports(
        db=db,
        report_date=date_filter,
        system_id=system_id,
        environment_id=environment_id,
        skip=skip,
        limit=limit
    )
    return reports


@router.get("/{report_id}", response_model=ReportResponse)
def get_report_detail(
    report_id: int,
    db: Session = Depends(get_db)
):
    """
    获取报告详情

    - **report_id**: 报告ID
    """
    generator = get_report_generator()
    report = generator.get_report(db, report_id)

    if not report:
        raise HTTPException(status_code=404, detail="报告不存在")

    return report


@router.delete("/{report_id}", status_code=204)
def delete_report(
    report_id: int,
    db: Session = Depends(get_db)
):
    """
    删除报告

    - **report_id**: 报告ID
    """
    report = db.query(Report).filter(Report.id == report_id).first()

    if not report:
        raise HTTPException(status_code=404, detail="报告不存在")

    db.delete(report)
    db.commit()

    return None