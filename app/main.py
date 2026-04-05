from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import init_db
from app.api import systems, resources, inspections, reports, alerts

# 创建应用
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="资源巡检系统 API",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    """应用启动时初始化数据库"""
    init_db()


@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "资源巡检系统",
        "version": settings.APP_VERSION,
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy"}

# 注册路由
app.include_router(systems.router, prefix="/api/systems", tags=["系统管理"])
app.include_router(resources.router, prefix="/api/resources", tags=["资源管理"])
app.include_router(inspections.router, prefix="/api/inspections", tags=["巡检管理"])
app.include_router(reports.router, prefix="/api/reports", tags=["报告管理"])
app.include_router(alerts.router, prefix="/api/alerts", tags=["告警管理"])