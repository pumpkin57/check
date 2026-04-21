from app.schemas.system import SystemCreate, SystemUpdate, SystemResponse
from app.schemas.resource import ResourceCreate, ResourceUpdate, ResourceResponse
from app.schemas.inspection import (
    InspectionTaskCreate,
    InspectionTaskResponse,
    InspectionResultResponse
)
from app.schemas.report import (
    ReportGenerateRequest,
    ReportResponse,
    ReportSummary,
    ReportContent,
    ResourceDetail
)

__all__ = [
    "SystemCreate",
    "SystemUpdate",
    "SystemResponse",
    "ResourceCreate",
    "ResourceUpdate",
    "ResourceResponse",
    "InspectionTaskCreate",
    "InspectionTaskResponse",
    "InspectionResultResponse",
    "ReportGenerateRequest",
    "ReportResponse",
    "ReportSummary",
    "ReportContent",
    "ResourceDetail",
]