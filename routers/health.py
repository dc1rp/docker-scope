from fastapi import APIRouter
from fastapi.responses import Response

router = APIRouter()


@router.get("/alive", tags=["health"])
def alive() -> Response:
    return Response(status_code=204)
