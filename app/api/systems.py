from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.database import get_db
from app.models.system import System, Environment
from app.schemas.system import (
    SystemCreate,
    SystemUpdate,
    SystemResponse,
    EnvironmentCreate,
    EnvironmentResponse
)

router = APIRouter()


# 系统管理
@router.post("/", response_model=SystemResponse)
def create_system(system: SystemCreate, db: Session = Depends(get_db)):
    """创建系统"""
    db_system = System(**system.dict())
    db.add(db_system)
    db.commit()
    db.refresh(db_system)
    return db_system


@router.get("/", response_model=List[SystemResponse])
def list_systems(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """列出所有系统"""
    systems = db.query(System).offset(skip).limit(limit).all()
    return systems


@router.get("/{system_id}", response_model=SystemResponse)
def get_system(system_id: int, db: Session = Depends(get_db)):
    """获取单个系统"""
    system = db.query(System).filter(System.id == system_id).first()
    if not system:
        raise HTTPException(status_code=404, detail="系统不存在")
    return system


@router.put("/{system_id}", response_model=SystemResponse)
def update_system(system_id: int, system: SystemUpdate, db: Session = Depends(get_db)):
    """更新系统"""
    db_system = db.query(System).filter(System.id == system_id).first()
    if not db_system:
        raise HTTPException(status_code=404, detail="系统不存在")

    update_data = system.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_system, key, value)

    db.commit()
    db.refresh(db_system)
    return db_system


@router.delete("/{system_id}")
def delete_system(system_id: int, db: Session = Depends(get_db)):
    """删除系统"""
    system = db.query(System).filter(System.id == system_id).first()
    if not system:
        raise HTTPException(status_code=404, detail="系统不存在")

    db.delete(system)
    db.commit()
    return {"message": "系统已删除"}


# 环境管理
@router.post("/environments/", response_model=EnvironmentResponse)
def create_environment(environment: EnvironmentCreate, db: Session = Depends(get_db)):
    """创建环境"""
    db_environment = Environment(**environment.dict())
    db.add(db_environment)
    db.commit()
    db.refresh(db_environment)
    return db_environment


@router.get("/environments/", response_model=List[EnvironmentResponse])
def list_environments(
    system_id: Optional[int] = Query(None, description="按系统ID筛选"),
    db: Session = Depends(get_db)
):
    """列出环境，支持按系统筛选"""
    query = db.query(Environment)

    if system_id:
        query = query.filter(Environment.system_id == system_id)

    environments = query.all()
    # 关联系统名称
    result = []
    for env in environments:
        env_dict = {
            "id": env.id,
            "name": env.name,
            "description": env.description,
            "system_id": env.system_id,
            "system_name": env.system.name if env.system else None,
            "enabled": env.enabled,
            "created_at": env.created_at,
            "updated_at": env.updated_at
        }
        result.append(env_dict)
    return result