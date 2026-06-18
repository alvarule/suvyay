from fastapi import APIRouter, status, Query

from suvyay.database.core import db_dependency
from suvyay.modules.auth.services import user_dependency, master_key_dependency
from . import services


router = APIRouter(
    prefix='/ai',
    tags=['AI']
)


@router.get("/chat", status_code=status.HTTP_200_OK)
async def chat(
    db: db_dependency, 
    user: user_dependency, 
    master_key: master_key_dependency, 
    query: str = Query(description="User's query")
):
    return services.chat(
        db=db,
        user=user,
        master_key=master_key,
        query=query
    )

