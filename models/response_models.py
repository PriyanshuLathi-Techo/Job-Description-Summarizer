from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any


class AskmodQAPair(BaseModel):
    """
    Represents a question-answer pair from RAG retrieval.
    """
    question: str = Field(..., description="The question asked")
    answer: str = Field(..., description="The answer retrieved")
    source: Optional[str] = Field(None, description="Source of the answer")


class FileContentPair(BaseModel):
    """
    Represents a file path and its content.
    """
    file_path: str = Field(..., description="Path to the file")
    content: str = Field(..., description="Content of the file")
    start_line: Optional[int] = Field(None, description="Starting line number")
    end_line: Optional[int] = Field(None, description="Ending line number")


class GrepResult(BaseModel):
    """
    Represents a grep search result.
    """
    file_path: str = Field(..., description="Path to the file")
    line_number: int = Field(..., description="Line number of the match")
    matched_text: str = Field(..., description="The matched text")
    context: Optional[str] = Field(None, description="Context around the match")


class PredictionResponse(BaseModel):
    """
    Response model for the /prediction endpoint.
    
    Attributes:
        final_response: The natural language answer to the user's query
        askmod_qa_pairs: List of RAG retrieval results
        file_content_pairs: List of file contents used as evidence
        grep_results: List of grep search results
    """
    final_response: str = Field(..., description="Natural language answer to the query")
    askmod_qa_pairs: List[AskmodQAPair] = Field(default_factory=list, description="RAG retrieval results")
    file_content_pairs: List[FileContentPair] = Field(default_factory=list, description="File contents used as evidence")
    grep_results: List[GrepResult] = Field(default_factory=list, description="Grep search results")

    class Config:
        json_schema_extra = {
            "example": {
                "final_response": "User authentication is implemented using JWT tokens...",
                "askmod_qa_pairs": [],
                "file_content_pairs": [],
                "grep_results": []
            }
        }
