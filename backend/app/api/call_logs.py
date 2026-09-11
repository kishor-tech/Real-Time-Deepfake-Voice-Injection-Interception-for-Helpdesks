from fastapi import APIRouter, Query, HTTPException
from typing import List
from app.models.call_log import CallLogResponse, MetricsResponse
from app.services import call_service

router = APIRouter(prefix="/api/call-logs", tags=["Call Logs"])

@router.get("", response_model=List[CallLogResponse])
def get_logs(
    search: str = Query("", description="Search by Caller ID or Call ID"),
    status: str = Query("ALL", description="Filter by status")
):
    return call_service.fetch_call_logs(search=search, status=status)

@router.get("/metrics", response_model=MetricsResponse)
def get_metrics():
    return call_service.fetch_metrics()

@router.get("/{call_id}", response_model=CallLogResponse)
def get_single_call(call_id: str):
    call = call_service.fetch_call_by_id(call_id)
    if not call:
        raise HTTPException(status_code=404, detail="Call record not found")
    return call