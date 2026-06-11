from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any


class TechnicalContextAgentSetup(BaseModel):
    """
    Configuration model for the TechnicalContextAgent.
    Defines all toggleable configuration fields for tool enablement and model selection.
    """
    # Tool enablement flags
    use_grep_tool: bool = Field(default=True, description="Enable grep pattern search tool")
    use_glob_tool: bool = Field(default=True, description="Enable glob pattern matching tool")
    use_read_file_tool: bool = Field(default=True, description="Enable file content reading tool")
    use_web_search_tool: bool = Field(default=False, description="Enable web search tool")
    use_askmod_tool: bool = Field(default=True, description="Enable AskMod RAG retrieval tool")
    use_doc_retrieval_tool: bool = Field(default=False, description="Enable document retrieval tool")
    
    # LLM configuration
    llm_model: str = Field(default="gpt-4", description="LLM model to use for orchestration")
    temperature: float = Field(default=0.7, description="Temperature for LLM sampling")
    max_tokens: int = Field(default=4096, description="Maximum tokens for LLM response")
    
    # Agent behavior flags
    use_local_tools: bool = Field(default=False, description="Use local tools instead of backend tools")
    use_codemon_tool: bool = Field(default=False, description="Enable Codemon parser tool")
    use_widget_maker: bool = Field(default=False, description="Enable widget maker context")
    
    # Context settings
    max_chat_history_tokens: int = Field(default=8000, description="Maximum tokens for chat history")
    enable_chat_summarization: bool = Field(default=True, description="Enable parallel chat history summarization")
    
    class Config:
        json_schema_extra = {
            "example": {
                "use_grep_tool": True,
                "use_glob_tool": True,
                "use_read_file_tool": True,
                "use_web_search_tool": False,
                "use_askmod_tool": True,
                "llm_model": "gpt-4",
                "temperature": 0.7,
                "max_tokens": 4096
            }
        }
    
    @classmethod
    def get_default_value(cls, field_name: str) -> Any:
        """
        Get the default value for a configuration field.
        Used as fallback when a key is absent from the resolved config dict.
        """
        field = cls.model_fields.get(field_name)
        if field and field.default is not None:
            return field.default
        return None


class SessionInfo(BaseModel):
    """
    Session information passed to the agent.
    """
    session_id: str = Field(..., description="Unique session identifier")
    user_id: Optional[str] = Field(None, description="User identifier")
    project_id: Optional[str] = Field(None, description="Project identifier")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional session metadata")


class CommonOrchestratorConfig(BaseModel):
    """
    Configuration for the CommonOrchestratorCallTool.
    """
    llm_type: str = Field(default="openai", description="Type of LLM integration")
    model_name: str = Field(default="gpt-4", description="Name of the LLM model")
    temperature: float = Field(default=0.7, description="Temperature for sampling")
    max_tokens: int = Field(default=4096, description="Maximum tokens for response")
    system_prompt: str = Field(default="", description="System prompt for the orchestrator")
    context: Optional[str] = Field(None, description="Additional context for the orchestrator")
    max_iterations: int = Field(default=10, description="Maximum iterations for tool execution loop")
