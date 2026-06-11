import logging
from typing import Any, Dict, List, Optional, Tuple

from models.agent_config import TechnicalContextAgentSetup, SessionInfo, CommonOrchestratorConfig
from models.request_models import PredictionRequest
from models.response_models import PredictionResponse
from tools.base_tool import ToolBase
from tools.askmod_tool import AskModTool
from tools.read_files_tool import ReadFilesContentTool
from tools.grep_tool import GrepTool
from tools.glob_tool import GlobPatternSearchTool
from tools.common_orchestrator import CommonOrchestratorCallTool
from services.artifact_extractor import ArtifactExtractor

logger = logging.getLogger(__name__)


class TechnicalContextAgent:
    """
    The primary agent for gathering technical context about a codebase.
    Orchestrates tool execution and LLM inference to answer technical questions.
    """
    
    CONFIG_CLASS = TechnicalContextAgentSetup
    
    def __init__(self):
        """
        Initialize the TechnicalContextAgent.
        """
        self.session_id: Optional[str] = None
        self.session_info: Optional[SessionInfo] = None
        self.payload: Optional[PredictionRequest] = None
        self.config: Optional[TechnicalContextAgentSetup] = None
        self.tools: List[ToolBase] = []
        self.manager_llm_tool: Optional[Any] = None
        self.is_setup = False
        self.response: Optional[str] = None
    
    async def setup(
        self,
        config: Dict[str, Any],
        session_info: SessionInfo,
        data: PredictionRequest
    ) -> None:
        """
        Initialize the agent with configuration and session context.
        This method sets up all tools and the orchestrator LLM.
        
        Args:
            config: Configuration dictionary with tool enablement flags
            session_info: Session information including session_id and user_id
            data: The prediction request containing query and metadata
        
        Raises:
            Exception: If setup fails critically
        """
        try:
            logger.info(f"Setting up TechnicalContextAgent for session_id={session_info.session_id}")
            
            # Bind session state
            self.session_id = session_info.session_id
            self.session_info = session_info
            self.payload = data
            
            # Resolve configuration with defaults
            self.config = self._resolve_config(config)
            logger.debug(f"Agent config resolved: {self.config}")
            
            # Register tools based on configuration
            await self._register_tools()
            logger.info(f"Registered {len(self.tools)} tools")
            
            # Initialize orchestrator LLM
            await self._setup_orchestrator()
            logger.info(f"Orchestrator LLM initialized")
            
            self.is_setup = True
            logger.info(f"TechnicalContextAgent setup complete for session_id={self.session_id}")
            
        except Exception as e:
            logger.error(f"Error setting up TechnicalContextAgent: {str(e)}")
            raise
    
    def _resolve_config(self, config: Dict[str, Any]) -> TechnicalContextAgentSetup:
        """
        Resolve configuration with defaults from TechnicalContextAgentSetup.
        
        Args:
            config: Configuration dictionary from request
        
        Returns:
            Resolved TechnicalContextAgentSetup instance
        """
        resolved = {}
        for field_name in self.CONFIG_CLASS.model_fields:
            if field_name in config:
                resolved[field_name] = config[field_name]
            else:
                default = self.CONFIG_CLASS.get_default_value(field_name)
                if default is not None:
                    resolved[field_name] = default
        
        return self.CONFIG_CLASS(**resolved)
    
    async def _register_tools(self) -> None:
        """
        Dynamically register tools based on agent configuration.
        """
        self.tools = []
        
        # Always include AskModTool if enabled
        if self.config.use_askmod_tool:
            tool = AskModTool()
            await tool.setup({"session_id": self.session_id})
            self.tools.append(tool)
            logger.debug(f"Registered AskModTool")
        
        # Register ReadFilesContentTool if enabled
        if self.config.use_read_file_tool:
            tool = ReadFilesContentTool()
            await tool.setup({"session_id": self.session_id})
            self.tools.append(tool)
            logger.debug(f"Registered ReadFilesContentTool")
        
        # Register GrepTool if enabled
        if self.config.use_grep_tool:
            tool = GrepTool()
            await tool.setup({"session_id": self.session_id})
            self.tools.append(tool)
            logger.debug(f"Registered GrepTool")
        
        # Register GlobPatternSearchTool if enabled
        if self.config.use_glob_tool:
            tool = GlobPatternSearchTool()
            await tool.setup({"session_id": self.session_id})
            self.tools.append(tool)
            logger.debug(f"Registered GlobPatternSearchTool")
    
    async def _setup_orchestrator(self) -> None:
        """
        Initialize the CommonOrchestratorCallTool with registered tools.
        """
        try:
            # Create orchestrator configuration
            orchestrator_config = CommonOrchestratorConfig(
                llm_type="openai",
                model_name=self.config.llm_model,
                temperature=self.config.temperature,
                max_tokens=self.config.max_tokens,
                system_prompt=self._build_system_prompt(),
                max_iterations=10
            )
            
            # Instantiate and setup the orchestrator
            self.manager_llm_tool = CommonOrchestratorCallTool()
            await self.manager_llm_tool.setup(
                tools=self.tools,
                config=orchestrator_config
            )
            
            logger.debug(f"Orchestrator setup complete with {len(self.tools)} tools")
        except Exception as e:
            logger.error(f"Error setting up orchestrator: {str(e)}")
            raise
    
    def _build_system_prompt(self) -> str:
        """
        Build the system prompt for the orchestrator LLM.
        
        Returns:
            System prompt string
        """
        return """You are a Technical Context Agent designed to help developers understand codebases.
        
Your role is to:
1. Answer technical questions about code structure and implementation
2. Help locate relevant files and code snippets
3. Explain architectural patterns and design decisions
4. Provide insights into dependencies and relationships between components

Use the available tools to gather information and provide accurate, well-cited answers."""
    
    async def run(
        self,
        user_query: str,
        existing_final_response: Optional[str] = None,
        **kwargs
    ) -> Tuple[str, Optional[str]]:
        """
        Execute the agent to answer a technical question.
        
        Args:
            user_query: The user's technical question
            existing_final_response: Optional previous response for incremental updates
            **kwargs: Additional arguments
        
        Returns:
            Tuple of (response_text, citations_id)
        """
        try:
            if not self.is_setup:
                raise RuntimeError("Agent not properly initialized. Call setup() first.")
            
            logger.info(f"Running agent for session_id={self.session_id}")
            logger.debug(f"User query: {user_query}")
            
            # Step A4: Core Orchestration Loop with ReAct Pattern
            if self.manager_llm_tool is None:
                raise RuntimeError("Orchestrator not initialized")
            
            # Build the final user prompt
            final_prompt = self._build_user_prompt(user_query, existing_final_response)
            
            # Execute the orchestration loop
            self.response = await self.manager_llm_tool.run(
                query=final_prompt,
                trace=kwargs.get('trace'),
                next_trace=kwargs.get('next_trace')
            )
            
            # Step A6: Extract and Structure Artifacts from Orchestrator Chat History
            logger.debug(f"Extracting artifacts from {len(self.manager_llm_tool.chat_history)} messages")
            askmod_pairs, file_pairs, grep_results, final_response = ArtifactExtractor.build_pairs(
                self.manager_llm_tool.chat_history
            )
            
            # Store extracted artifacts for later persistence
            self.extracted_artifacts = {
                "askmod_qa_pairs": askmod_pairs,
                "file_content_pairs": file_pairs,
                "grep_results": grep_results,
                "final_response": final_response or self.response
            }
            
            logger.info(
                f"Artifacts extracted: {len(askmod_pairs)} QA pairs, "
                f"{len(file_pairs)} file contents, {len(grep_results)} grep results"
            )
            
            # TODO: Implement artifact persistence (Step A7)
            
            logger.info(f"Agent execution complete for session_id={self.session_id}")
            return (self.response, None)
            
        except Exception as e:
            logger.error(f"Error executing agent: {str(e)}")
            raise
    
    def _build_user_prompt(self, user_query: str, existing_response: Optional[str] = None) -> str:
        """
        Build the final user prompt with context.
        
        Args:
            user_query: The user's query
            existing_response: Optional previous response for incremental updates
        
        Returns:
            Formatted prompt string
        """
        prompt = f"""You are a Technical Context Agent helping developers understand codebases.

User Query:
{user_query}

Your task is to:
1. Use the available tools to gather relevant information
2. Provide a comprehensive answer with specific code references
3. Explain architectural patterns and design decisions
4. Cite the specific files and line numbers you reference
"""
        
        if existing_response:
            prompt += f"\n\nPrevious Response (for incremental updates):\n{existing_response}"
        
        return prompt
