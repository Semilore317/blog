from fastapi import APIRouter

router = APIRouter(
    prefix="/health",
    tags=["Health"],
)


@router.get("/live")
async def liveness_check() -> dict[str, str]:
    """Confirm that the API process is alive."""
    return {"status": "ok"}


@router.get("/ready")
async def readiness_check() -> dict[str, str]:
    """Confirm the API process is ready."""
    return {"status": "ok"}
