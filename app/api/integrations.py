from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
import httpx
import time
from app.database import get_db
from app.models.integration import Integration, IntegrationMetric
from app.models.resource import ResourceMetricConfig
from app.schemas.integration import (
    IntegrationCreate, IntegrationUpdate, IntegrationResponse, IntegrationTestResult,
    IntegrationMetricCreate, IntegrationMetricResponse,
    ResourceMetricConfigCreate, ResourceMetricConfigResponse
)

router = APIRouter()


def build_auth_headers(integration: Integration) -> dict:
    """根据认证类型构建请求头"""
    headers = integration.headers or {}
    auth_config = integration.auth_config or {}

    if integration.auth_type == 'basic':
        username = auth_config.get('username')
        password = auth_config.get('password')
        if username and password:
            import base64
            credentials = base64.b64encode(f"{username}:{password}".encode()).decode()
            headers['Authorization'] = f"Basic {credentials}"

    elif integration.auth_type == 'token':
        token = auth_config.get('token')
        if token:
            headers['Authorization'] = f"Bearer {token}"

    elif integration.auth_type == 'api_key':
        key_name = auth_config.get('key_name', 'X-API-Key')
        key_value = auth_config.get('key_value')
        if key_value:
            headers[key_name] = key_value

    elif integration.auth_type == 'aksk':
        access_key = auth_config.get('access_key')
        secret_key = auth_config.get('secret_key')
        if access_key and secret_key:
            headers['X-Access-Key'] = access_key
            headers['X-Secret-Key'] = secret_key

    return headers


# ============== 伙伴接口管理 ==============

@router.post("/", response_model=IntegrationResponse)
def create_integration(integration: IntegrationCreate, db: Session = Depends(get_db)):
    """创建伙伴接口"""
    integration_data = integration.model_dump(exclude={'metrics'})
    db_integration = Integration(**integration_data)

    # 处理指标配置
    if integration.metrics:
        for metric_data in integration.metrics:
            db_metric = IntegrationMetric(
                integration=db_integration,
                **metric_data.model_dump()
            )
            db.add(db_metric)

    db.add(db_integration)
    db.commit()
    db.refresh(db_integration)
    return db_integration


@router.get("/", response_model=List[IntegrationResponse])
def list_integrations(
    type: Optional[str] = Query(None),
    enabled: Optional[bool] = Query(None),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """列出伙伴接口，支持筛选"""
    query = db.query(Integration)

    if type:
        query = query.filter(Integration.type == type)
    if enabled is not None:
        query = query.filter(Integration.enabled == enabled)

    integrations = query.offset(skip).limit(limit).all()
    return integrations


@router.get("/{integration_id}", response_model=IntegrationResponse)
def get_integration(integration_id: int, db: Session = Depends(get_db)):
    """获取单个伙伴接口"""
    integration = db.query(Integration).filter(Integration.id == integration_id).first()
    if not integration:
        raise HTTPException(status_code=404, detail="接口不存在")
    return integration


@router.put("/{integration_id}", response_model=IntegrationResponse)
def update_integration(integration_id: int, integration: IntegrationUpdate, db: Session = Depends(get_db)):
    """更新伙伴接口"""
    db_integration = db.query(Integration).filter(Integration.id == integration_id).first()
    if not db_integration:
        raise HTTPException(status_code=404, detail="接口不存在")

    update_data = integration.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_integration, key, value)

    db.commit()
    db.refresh(db_integration)
    return db_integration


@router.delete("/{integration_id}")
def delete_integration(integration_id: int, db: Session = Depends(get_db)):
    """删除伙伴接口"""
    integration = db.query(Integration).filter(Integration.id == integration_id).first()
    if not integration:
        raise HTTPException(status_code=404, detail="接口不存在")

    db.delete(integration)
    db.commit()
    return {"message": "接口已删除"}


@router.post("/{integration_id}/test", response_model=IntegrationTestResult)
async def test_integration(integration_id: int, db: Session = Depends(get_db)):
    """测试伙伴接口连接"""
    integration = db.query(Integration).filter(Integration.id == integration_id).first()
    if not integration:
        raise HTTPException(status_code=404, detail="接口不存在")

    if not integration.base_url:
        return IntegrationTestResult(success=False, message="未配置接口地址")

    try:
        headers = build_auth_headers(integration)
        timeout = integration.timeout or 30

        start_time = time.time()
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.get(integration.base_url, headers=headers)
        end_time = time.time()

        response_time = (end_time - start_time) * 1000

        if response.status_code < 400:
            return IntegrationTestResult(
                success=True,
                message=f"连接成功，状态码: {response.status_code}",
                response_time=response_time
            )
        else:
            return IntegrationTestResult(
                success=False,
                message=f"连接失败，状态码: {response.status_code}",
                response_time=response_time
            )

    except httpx.TimeoutException:
        return IntegrationTestResult(success=False, message="连接超时")
    except httpx.ConnectError:
        return IntegrationTestResult(success=False, message="无法连接到服务器")
    except Exception as e:
        return IntegrationTestResult(success=False, message=f"测试失败: {str(e)}")


# ============== 指标配置管理 ==============

@router.get("/{integration_id}/metrics", response_model=List[IntegrationMetricResponse])
def list_integration_metrics(integration_id: int, db: Session = Depends(get_db)):
    """获取接口的指标列表"""
    metrics = db.query(IntegrationMetric).filter(IntegrationMetric.integration_id == integration_id).all()
    return metrics


@router.post("/{integration_id}/metrics", response_model=IntegrationMetricResponse)
def create_integration_metric(integration_id: int, metric: IntegrationMetricCreate, db: Session = Depends(get_db)):
    """为接口添加指标"""
    # 检查接口存在
    integration = db.query(Integration).filter(Integration.id == integration_id).first()
    if not integration:
        raise HTTPException(status_code=404, detail="接口不存在")

    db_metric = IntegrationMetric(integration_id=integration_id, **metric.model_dump())
    db.add(db_metric)
    db.commit()
    db.refresh(db_metric)
    return db_metric


@router.delete("/{integration_id}/metrics/{metric_id}")
def delete_integration_metric(integration_id: int, metric_id: int, db: Session = Depends(get_db)):
    """删除接口指标"""
    metric = db.query(IntegrationMetric).filter(
        IntegrationMetric.id == metric_id,
        IntegrationMetric.integration_id == integration_id
    ).first()
    if not metric:
        raise HTTPException(status_code=404, detail="指标不存在")

    db.delete(metric)
    db.commit()
    return {"message": "指标已删除"}