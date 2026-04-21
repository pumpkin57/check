from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models.inspection import InspectionTask, InspectionResult, InspectionTaskResource
from app.models.resource import Resource
from app.models.system import System, Environment
from app.schemas.inspection import (
    InspectionTaskCreate, InspectionTaskUpdate, InspectionTaskResponse, InspectionResultResponse
)
from app.core.inspector import get_inspector
from app.core.scheduler import get_scheduler

router = APIRouter()


def _task_to_response(task: InspectionTask) -> dict:
    """转换任务对象为响应字典"""
    try:
        system_name = task.system.name if task.system and hasattr(task.system, 'name') else None
    except Exception:
        system_name = None

    try:
        environment_name = task.environment.name if task.environment and hasattr(task.environment, 'name') else None
    except Exception:
        environment_name = None

    # 获取关联的资源ID列表
    resource_ids = [tr.resource_id for tr in task.task_resources]

    return {
        "id": task.id,
        "name": task.name,
        "inspection_type": task.inspection_type,
        "schedule": task.schedule,
        "system_id": task.system_id,
        "system_name": system_name,
        "environment_id": task.environment_id,
        "environment_name": environment_name,
        "resource_ids": resource_ids,
        "status": task.status or 'idle',
        "last_run_at": task.last_run_at,
        "last_run_status": task.last_run_status,
        "enabled": task.enabled,
        "created_at": task.created_at
    }


def _update_task_resources(task: InspectionTask, resource_ids: List[int], db: Session):
    """更新任务的资源关联"""
    # 删除旧的关联
    db.query(InspectionTaskResource).filter(
        InspectionTaskResource.task_id == task.id
    ).delete()

    # 添加新的关联
    for resource_id in resource_ids:
        task_resource = InspectionTaskResource(
            task_id=task.id,
            resource_id=resource_id
        )
        db.add(task_resource)


# 巡检任务管理
@router.post("/tasks/", response_model=InspectionTaskResponse)
def create_task(task: InspectionTaskCreate, db: Session = Depends(get_db)):
    """创建巡检任务"""
    resource_ids = task.resource_ids or []
    task_data = task.model_dump(exclude={'resource_ids'})

    db_task = InspectionTask(**task_data)
    db.add(db_task)
    db.commit()
    db.refresh(db_task)

    # 处理资源关联
    if resource_ids:
        _update_task_resources(db_task, resource_ids, db)
        db.commit()

    # 如果任务启用且有调度配置，添加到调度器
    if db_task.enabled and db_task.schedule:
        scheduler = get_scheduler()
        try:
            scheduler.add_job(db_task)
        except Exception as e:
            import logging
            logging.getLogger(__name__).error(f"添加调度任务失败: {e}")

    return _task_to_response(db_task)


@router.get("/tasks/", response_model=List[InspectionTaskResponse])
def list_tasks(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """列出巡检任务"""
    tasks = db.query(InspectionTask).offset(skip).limit(limit).all()
    return [_task_to_response(t) for t in tasks]


@router.get("/tasks/{task_id}", response_model=InspectionTaskResponse)
def get_task(task_id: int, db: Session = Depends(get_db)):
    """获取单个巡检任务"""
    task = db.query(InspectionTask).filter(InspectionTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return _task_to_response(task)


@router.delete("/tasks/{task_id}")
def delete_task(task_id: int, db: Session = Depends(get_db)):
    """删除巡检任务"""
    task = db.query(InspectionTask).filter(InspectionTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    # 从调度器移除
    scheduler = get_scheduler()
    job_id = f"inspection_task_{task_id}"
    try:
        scheduler.remove_job(job_id)
    except Exception:
        pass  # 忽略不存在的任务

    db.delete(task)
    db.commit()
    return {"message": "任务已删除"}


@router.patch("/tasks/{task_id}", response_model=InspectionTaskResponse)
def update_task_partial(task_id: int, update_data: InspectionTaskUpdate, db: Session = Depends(get_db)):
    """部分更新任务（如启用/禁用、修改 schedule）"""
    task = db.query(InspectionTask).filter(InspectionTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    # 更新数据库
    update_dict = update_data.model_dump(exclude_unset=True)

    # 处理资源关联
    if 'resource_ids' in update_dict:
        resource_ids = update_dict.pop('resource_ids')
        if resource_ids is not None:
            _update_task_resources(task, resource_ids, db)

    for key, value in update_dict.items():
        setattr(task, key, value)
    db.commit()
    db.refresh(task)

    # 检查是否需要重新调度
    needs_reschedule = 'schedule' in update_dict or 'enabled' in update_dict
    if needs_reschedule:
        scheduler = get_scheduler()
        scheduler.update_job(task)

    return _task_to_response(task)


@router.put("/tasks/{task_id}", response_model=InspectionTaskResponse)
def update_task(task_id: int, task: InspectionTaskCreate, db: Session = Depends(get_db)):
    """完整更新任务"""
    db_task = db.query(InspectionTask).filter(InspectionTask.id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=404, detail="任务不存在")

    # 更新数据库
    task_data = task.model_dump(exclude={'resource_ids'})
    for key, value in task_data.items():
        setattr(db_task, key, value)

    # 更新资源关联
    if task.resource_ids is not None:
        _update_task_resources(db_task, task.resource_ids, db)

    db.commit()
    db.refresh(db_task)

    # 重新调度
    scheduler = get_scheduler()
    scheduler.update_job(db_task)

    return _task_to_response(db_task)


# 巡检结果
@router.get("/results/", response_model=List[InspectionResultResponse])
def list_results(
    task_id: int = None,
    resource_id: int = None,
    system_id: int = None,
    status: str = None,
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
    if status:
        query = query.filter(InspectionResult.status == status)

    # 按系统筛选
    if system_id:
        query = query.join(Resource).filter(Resource.system_id == system_id)

    results = query.order_by(InspectionResult.executed_at.desc()).offset(skip).limit(limit).all()

    # 添加资源和系统信息
    response = []
    for r in results:
        resource = r.resource
        system_name = r.system_name or (resource.system.name if resource and resource.system else None)
        environment_name = r.environment_name or (resource.environment.name if resource and resource.environment else None)

        r_dict = {
            "id": r.id,
            "task_id": r.task_id,
            "task_name": r.task_name,
            "system_name": system_name,
            "environment_name": environment_name,
            "resource_id": r.resource_id,
            "resource_name": r.resource_name or (resource.name if resource else None),
            "status": r.status,
            "task_status": r.task_status,
            "metrics": r.metrics,
            "message": r.message,
            "executed_at": r.executed_at,
            "finished_at": r.finished_at,
            "duration": r.duration
        }
        response.append(r_dict)

    return response


@router.delete("/results/{result_id}")
def delete_result(result_id: int, db: Session = Depends(get_db)):
    """删除单个巡检结果"""
    result = db.query(InspectionResult).filter(InspectionResult.id == result_id).first()
    if not result:
        raise HTTPException(status_code=404, detail="巡检结果不存在")
    db.delete(result)
    db.commit()
    return {"message": "巡检结果已删除"}


@router.post("/results/batch-delete")
def batch_delete_results(result_ids: List[int], db: Session = Depends(get_db)):
    """批量删除巡检结果"""
    if not result_ids:
        raise HTTPException(status_code=400, detail="请选择要删除的结果")

    deleted_count = db.query(InspectionResult).filter(
        InspectionResult.id.in_(result_ids)
    ).delete(synchronize_session=False)
    db.commit()

    return {"message": f"已删除 {deleted_count} 条巡检结果", "deleted_count": deleted_count}


@router.post("/execute/{task_id}")
def execute_inspection(task_id: int, db: Session = Depends(get_db)):
    """手动执行巡检 - 巡检指定系统+环境下的所有资源"""
    task = db.query(InspectionTask).filter(InspectionTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    # 更新任务状态为运行中
    task.status = 'running'
    db.commit()

    try:
        # 根据系统+环境获取所有资源
        resources = db.query(Resource).filter(
            Resource.system_id == task.system_id,
            Resource.environment_id == task.environment_id,
            Resource.enabled == True
        ).all()

        if not resources:
            task.status = 'idle'
            task.last_run_status = 'failed'
            db.commit()
            raise HTTPException(status_code=400, detail="该系统+环境下没有启用的资源")

        # 使用巡检引擎批量执行
        inspector = get_inspector()
        results = inspector.inspect_resources(resources)

        # 保存所有结果
        saved_results = []
        success_count = 0
        for result in results:
            # 计算整体状态
            status = result.status.value if hasattr(result.status, 'value') else result.status
            if status == 'normal':
                success_count += 1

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
            from datetime import datetime
            db_result = InspectionResult(
                task_id=task_id,
                task_name=task.name,
                system_name=task.system.name if task.system else None,
                environment_name=task.environment.name if task.environment else None,
                resource_id=result.resource_id,
                resource_name=result.resource_name,
                status=status,
                task_status='success' if status == 'normal' else 'failed',
                metrics=metrics_data,
                message=result.message,
                executed_at=datetime.now(),
                finished_at=datetime.now(),
                duration=result.duration
            )
            db.add(db_result)
            saved_results.append({
                "resource_id": result.resource_id,
                "resource_name": result.resource_name,
                "status": status,
                "metrics_count": len(result.metrics)
            })

        # 更新任务状态
        from datetime import datetime
        task.status = 'idle'
        task.last_run_at = datetime.now()
        if success_count == len(resources):
            task.last_run_status = 'success'
        elif success_count > 0:
            task.last_run_status = 'partial'
        else:
            task.last_run_status = 'failed'

        db.commit()

        return {
            "message": f"巡检已完成，共巡检 {len(resources)} 个资源",
            "task_id": task_id,
            "system_name": task.system.name if task.system else None,
            "environment_name": task.environment.name if task.environment else None,
            "results": saved_results,
            "task": _task_to_response(task)  # 返回更新后的任务信息
        }
    except Exception as e:
        # 发生错误时恢复状态
        task.status = 'idle'
        from datetime import datetime
        task.last_run_at = datetime.now()
        task.last_run_status = 'failed'
        db.commit()
        raise