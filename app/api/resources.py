from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.database import get_db
from app.models.resource import Resource, ResourceMetricConfig
from app.models.system import System, Environment
from app.models.integration import Integration
from app.schemas.resource import ResourceCreate, ResourceUpdate, ResourceResponse
from app.schemas.integration import ResourceMetricConfigCreate, ResourceMetricConfigResponse

router = APIRouter()


@router.post("/", response_model=ResourceResponse)
def create_resource(resource: ResourceCreate, db: Session = Depends(get_db)):
    """创建资源"""
    # 校验系统存在
    system = db.query(System).filter(System.id == resource.system_id).first()
    if not system:
        raise HTTPException(status_code=400, detail="所选系统不存在")

    # 校验环境存在且属于该系统
    environment = db.query(Environment).filter(
        Environment.id == resource.environment_id,
        Environment.system_id == resource.system_id
    ).first()
    if not environment:
        raise HTTPException(status_code=400, detail="所选环境不存在或不属于该系统")

    db_resource = Resource(**resource.model_dump())
    db.add(db_resource)
    db.commit()
    db.refresh(db_resource)
    return {
        "id": db_resource.id,
        "business_use": db_resource.business_use,
        "display_name": db_resource.display_name,
        "name": db_resource.name,
        "type": db_resource.type,
        "host": db_resource.host,
        "port": db_resource.port,
        "credentials": db_resource.credentials,
        "tags": db_resource.tags,
        "system_id": db_resource.system_id,
        "system_name": db_resource.system.name if db_resource.system else None,
        "environment_id": db_resource.environment_id,
        "environment_name": db_resource.environment.name if db_resource.environment else None,
        "enabled": db_resource.enabled,
        "created_at": db_resource.created_at,
        "updated_at": db_resource.updated_at
    }


@router.get("/", response_model=List[ResourceResponse])
def list_resources(
    type: Optional[str] = Query(None),
    system_id: Optional[int] = Query(None),
    environment_id: Optional[int] = Query(None),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """列出资源，支持筛选"""
    query = db.query(Resource)

    if type:
        query = query.filter(Resource.type == type)
    if system_id:
        query = query.filter(Resource.system_id == system_id)
    if environment_id:
        query = query.filter(Resource.environment_id == environment_id)

    resources = query.offset(skip).limit(limit).all()
    # 关联系统名称和环境名称
    result = []
    for r in resources:
        r_dict = {
            "id": r.id,
            "business_use": r.business_use,
            "display_name": r.display_name,
            "name": r.name,
            "type": r.type,
            "host": r.host,
            "port": r.port,
            "credentials": r.credentials,
            "tags": r.tags,
            "system_id": r.system_id,
            "system_name": r.system.name if r.system else None,
            "environment_id": r.environment_id,
            "environment_name": r.environment.name if r.environment else None,
            "enabled": r.enabled,
            "created_at": r.created_at,
            "updated_at": r.updated_at
        }
        result.append(r_dict)
    return result


@router.get("/{resource_id}", response_model=ResourceResponse)
def get_resource(resource_id: int, db: Session = Depends(get_db)):
    """获取单个资源"""
    resource = db.query(Resource).filter(Resource.id == resource_id).first()
    if not resource:
        raise HTTPException(status_code=404, detail="资源不存在")
    # 返回关联名称
    return {
        "id": resource.id,
        "business_use": resource.business_use,
        "display_name": resource.display_name,
        "name": resource.name,
        "type": resource.type,
        "host": resource.host,
        "port": resource.port,
        "credentials": resource.credentials,
        "tags": resource.tags,
        "system_id": resource.system_id,
        "system_name": resource.system.name if resource.system else None,
        "environment_id": resource.environment_id,
        "environment_name": resource.environment.name if resource.environment else None,
        "enabled": resource.enabled,
        "created_at": resource.created_at,
        "updated_at": resource.updated_at
    }


@router.put("/{resource_id}", response_model=ResourceResponse)
def update_resource(resource_id: int, resource: ResourceUpdate, db: Session = Depends(get_db)):
    """更新资源"""
    db_resource = db.query(Resource).filter(Resource.id == resource_id).first()
    if not db_resource:
        raise HTTPException(status_code=404, detail="资源不存在")

    update_data = resource.model_dump(exclude_unset=True)

    # 如果更新了系统或环境，需要校验
    new_system_id = update_data.get('system_id', db_resource.system_id)
    new_environment_id = update_data.get('environment_id', db_resource.environment_id)

    if new_system_id and new_environment_id:
        # 校验环境属于该系统
        environment = db.query(Environment).filter(
            Environment.id == new_environment_id,
            Environment.system_id == new_system_id
        ).first()
        if not environment:
            raise HTTPException(status_code=400, detail="所选环境不存在或不属于该系统")

    for key, value in update_data.items():
        setattr(db_resource, key, value)

    db.commit()
    db.refresh(db_resource)
    # 返回关联名称
    return {
        "id": db_resource.id,
        "business_use": db_resource.business_use,
        "display_name": db_resource.display_name,
        "name": db_resource.name,
        "type": db_resource.type,
        "host": db_resource.host,
        "port": db_resource.port,
        "credentials": db_resource.credentials,
        "tags": db_resource.tags,
        "system_id": db_resource.system_id,
        "system_name": db_resource.system.name if db_resource.system else None,
        "environment_id": db_resource.environment_id,
        "environment_name": db_resource.environment.name if db_resource.environment else None,
        "enabled": db_resource.enabled,
        "created_at": db_resource.created_at,
        "updated_at": db_resource.updated_at
    }


@router.delete("/{resource_id}")
def delete_resource(resource_id: int, db: Session = Depends(get_db)):
    """删除资源"""
    resource = db.query(Resource).filter(Resource.id == resource_id).first()
    if not resource:
        raise HTTPException(status_code=404, detail="资源不存在")

    db.delete(resource)
    db.commit()
    return {"message": "资源已删除"}


# ============== 资源监控指标配置 ==============

@router.get("/{resource_id}/metrics", response_model=List[ResourceMetricConfigResponse])
def list_resource_metrics(resource_id: int, db: Session = Depends(get_db)):
    """获取资源的监控指标配置"""
    resource = db.query(Resource).filter(Resource.id == resource_id).first()
    if not resource:
        raise HTTPException(status_code=404, detail="资源不存在")

    configs = db.query(ResourceMetricConfig).filter(ResourceMetricConfig.resource_id == resource_id).all()
    return configs


@router.post("/{resource_id}/metrics", response_model=ResourceMetricConfigResponse)
def create_resource_metric(resource_id: int, config: ResourceMetricConfigCreate, db: Session = Depends(get_db)):
    """为资源添加监控指标配置"""
    # 检查资源存在
    resource = db.query(Resource).filter(Resource.id == resource_id).first()
    if not resource:
        raise HTTPException(status_code=404, detail="资源不存在")

    # 检查集成系统存在
    integration = db.query(Integration).filter(Integration.id == config.integration_id).first()
    if not integration:
        raise HTTPException(status_code=404, detail="集成系统不存在")

    db_config = ResourceMetricConfig(resource_id=resource_id, **config.model_dump())
    db.add(db_config)
    db.commit()
    db.refresh(db_config)
    return db_config


@router.delete("/{resource_id}/metrics/{config_id}")
def delete_resource_metric(resource_id: int, config_id: int, db: Session = Depends(get_db)):
    """删除资源的监控指标配置"""
    config = db.query(ResourceMetricConfig).filter(
        ResourceMetricConfig.id == config_id,
        ResourceMetricConfig.resource_id == resource_id
    ).first()
    if not config:
        raise HTTPException(status_code=404, detail="配置不存在")

    db.delete(config)
    db.commit()
    return {"message": "配置已删除"}