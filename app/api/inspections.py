from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models.inspection import InspectionTask, InspectionResult
from app.models.resource import Resource
from app.schemas.inspection import InspectionTaskCreate, InspectionTaskResponse, InspectionResultResponse
from app.core.inspector import get_inspector

router = APIRouter()


# 巡检任务管理
@router.post("/tasks/", response_model=InspectionTaskResponse)
def create_task(task: InspectionTaskCreate, db: Session = Depends(get_db)):
    """创建巡检任务"""
    db_task = InspectionTask(**task.model_dump())
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task


@router.get("/tasks/", response_model=List[InspectionTaskResponse])
def list_tasks(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """列出巡检任务"""
    tasks = db.query(InspectionTask).offset(skip).limit(limit).all()
    return tasks


@router.get("/tasks/{task_id}", response_model=InspectionTaskResponse)
def get_task(task_id: int, db: Session = Depends(get_db)):
    """获取单个巡检任务"""
    task = db.query(InspectionTask).filter(InspectionTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task


@router.delete("/tasks/{task_id}")
def delete_task(task_id: int, db: Session = Depends(get_db)):
    """删除巡检任务"""
    task = db.query(InspectionTask).filter(InspectionTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    db.delete(task)
    db.commit()
    return {"message": "任务已删除"}


# 巡检结果
@router.get("/results/", response_model=List[InspectionResultResponse])
def list_results(
    task_id: int = None,
    resource_id: int = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """列出巡检结果"""
    query = db.query(InspectionResult)

    if task_id:
        query = query.filter(InspectionResult.task_id == task_id)
    if resource_id:
        query = query.filter(InspectionResult.resource_id == resource_id)

    results = query.offset(skip).limit(limit).all()
    return results


@router.post("/execute/{task_id}")
def execute_inspection(task_id: int, db: Session = Depends(get_db)):
    """手动执行巡检"""
    task = db.query(InspectionTask).filter(InspectionTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    # 获取资源
    resource = db.query(Resource).filter(Resource.id == task.resource_id).first()
    if not resource:
        raise HTTPException(status_code=404, detail="资源不存在")

    # 使用巡检引擎执行
    inspector = get_inspector()
    result = inspector.inspect_resource(resource)

    # 计算整体状态
    status = result.status.value if hasattr(result.status, 'value') else result.status

    # 转换指标为字典
    metrics_data = [
        {
            "name": m.name,
            "value": m.value,
            "unit": m.unit,
            "status": m.status.value if hasattr(m.status, 'value') else m.status,
            "threshold": m.threshold,
            "message": m.message
        }
        for m in result.metrics
    ]

    # 保存结果
    db_result = InspectionResult(
        task_id=task_id,
        resource_id=task.resource_id,
        status=status,
        metrics=metrics_data,
        message=result.message,
        duration=result.duration
    )
    db.add(db_result)
    db.commit()
    db.refresh(db_result)

    return {
        "message": "巡检已执行",
        "result_id": db_result.id,
        "status": status,
        "metrics_count": len(result.metrics)
    }