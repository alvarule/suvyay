from typing import Optional, Any

from pydantic import BaseModel


class ChatResponseModel(BaseModel):
    success: bool
    message: str
    response: dict[str, Any]
    