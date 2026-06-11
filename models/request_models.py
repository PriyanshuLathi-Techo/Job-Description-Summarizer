from pydantic import BaseModel, Field
from typing import Optional


class PredictionRequest(BaseModel):
    """
    Request model for the /prediction endpoint.
    
    Attributes:
        preview_id: Unique session identifier for tracking and caching
        query: Natural language query about the codebase
        metadata: JSON-encoded string containing optional configuration overrides
    """
    preview_id: str = Field(..., description="Unique session identifier")
    query: str = Field(..., description="Natural language query about the codebase")
    metadata: str = Field(default="{}", description="JSON-encoded configuration overrides")

    class Config:
        json_schema_extra = {
            "example": {
                "preview_id": "session-123",
                "query": "How is user authentication implemented?",
                "metadata": '{"cache": true}'
            }
        }
