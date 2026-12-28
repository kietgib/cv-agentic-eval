"""Cổng HR: đơn ứng tuyển, hồ sơ ứng viên, thống kê."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import require_hr_user
from app.repositories import application_repository, cv_repository, jd_repository
from app.schemas.jobs import ApplicationStatusUpdate

router = APIRouter(dependencies=[Depends(require_hr_user)])


@router.get("/jds/{jd_id}/applications")
def list_applications(jd_id: str) -> list[dict]:
    found = jd_repository.get(jd_id)
    if not found:
        raise HTTPException(status_code=404, detail="Không tìm thấy vị trí")
    return application_repository.list_for_job(found[0])


@router.patch("/applications/{application_id}")
def update_application(application_id: UUID, update: ApplicationStatusUpdate) -> dict:
    if not application_repository.set_status(application_id, update.status):
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn ứng tuyển")
    return {"status": update.status}


@router.get("/cvs/{cv_id}")
def get_candidate(cv_id: UUID) -> dict:
    profile = cv_repository.get_profile(cv_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Không tìm thấy CV")
    return {**profile, "applications": application_repository.list_for_cv(cv_id)}


@router.get("/stats")
def get_stats() -> dict:
    return application_repository.stats()
