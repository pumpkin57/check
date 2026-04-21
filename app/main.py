from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path
from app.config import settings
from app.database import init_db
from app.api import systems, resources, inspections, reports, alerts, dictionaries, integrations, tools
from app.core.scheduler import get_scheduler

# 前端静态文件目录
frontend_dist = Path(__file__).parent.parent / "frontend" / "dist"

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
    """应用启动时初始化数据库和启动调度器"""
    init_db()
    scheduler = get_scheduler()
    scheduler.start()  # 启动调度器并加载所有启用的任务


@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭时停止调度器"""
    scheduler = get_scheduler()
    scheduler.stop()


@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy"}

@app.get("/api")
async def api_info():
    """API 信息"""
    return {
        "message": "资源巡检系统 API",
        "version": settings.APP_VERSION,
        "docs": "/docs"
    }

# 注册路由
app.include_router(systems.router, prefix="/api/systems", tags=["系统管理"])
app.include_router(resources.router, prefix="/api/resources", tags=["资源管理"])
app.include_router(inspections.router, prefix="/api/inspections", tags=["巡检管理"])
app.include_router(reports.router, prefix="/api/reports", tags=["报告管理"])
app.include_router(alerts.router, prefix="/api/alerts", tags=["告警管理"])
app.include_router(dictionaries.router, prefix="/api/dictionaries", tags=["数据字典"])
app.include_router(integrations.router, prefix="/api/integrations", tags=["伙伴接口"])
app.include_router(tools.router, prefix="/api/tools", tags=["工具"])

# 服务前端静态资源文件
if frontend_dist.exists():
    app.mount("/assets", StaticFiles(directory=str(frontend_dist / "assets")), name="assets")

# SPA fallback - 所有非 API 路由返回 index.html
@app.get("/{full_path:path}")
async def serve_spa(full_path: str):
    """处理前端路由，返回 index.html"""
    # API 路由不处理
    if full_path.startswith("api/") or full_path in ["docs", "redoc", "openapi.json", "health"]:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Not Found")

    # 检查是否是静态文件
    file_path = frontend_dist / full_path
    if file_path.exists() and file_path.is_file():
        return FileResponse(str(file_path))

    # 返回 index.html (SPA 路由)
    index_path = frontend_dist / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))

    return {"detail": "Not Found"}