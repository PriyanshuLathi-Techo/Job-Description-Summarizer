import json
import logging
from typing import Any, Dict, List, Optional, Tuple
import uuid

from tools.base_tool import ToolBase
from models.agent_config import CommonOrchestratorConfig
from services.token_manager import TokenManager

logger = logging.getLogger(__name__)


class CommonOrchestratorCallTool:
    """
    Core orchestration engine that implements the ReAct (Reasoning + Acting) pattern.
    Coordinates iterative LLM calls with dynamic tool execution to answer user queries.
    """
    
    def __init__(self):
        """
        Initialize the orchestrator tool.
        """
        self.config: Optional[CommonOrchestratorConfig] = None
        self.tools: Dict[str, ToolBase] = {}
        self.integration: Optional[Any] = None  # LLM integration (OpenAI, VertexAI, etc.)
        self.chat_history: List[Dict[str, Any]] = []
        self.token_manager: Optional[TokenManager] = None
        self.is_setup = False
    
    async def setup(
        self,
        tools: List[ToolBase],
        config: CommonOrchestratorConfig,
        tools_config: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Initialize the orchestrator with tools and configuration.
        
        Args:
            tools: List of ToolBase instances to register
            config: CommonOrchestratorConfig with LLM settings
            tools_config: Optional tool-specific configuration
        """
        try:
            logger.info(f"Setting up CommonOrchestratorCallTool with {len(tools)} tools")
            
            # Store configuration
            self.config = config
            
            # Register tools by name
            self.tools = {}
            for tool in tools:
                self.tools[tool.name] = tool
                logger.debug(f"Registered tool: {tool.name}")
            
            # Initialize token manager for context management
            self.token_manager = TokenManager(
                max_tokens=config.max_tokens,
                tokenizer_name="cl100k_base"  # Default for GPT-4
            )
            logger.debug(f"TokenManager initialized with max_tokens={config.max_tokens}")
            
            # TODO: Initialize LLM integration based on config.llm_type
            # if config.llm_type == "openai":
            #     from integrations.openai_integration import OpenAIIntegration
            #     self.integration = OpenAIIntegration(config)
            # elif config.llm_type == "vertexai":
            #     from integrations.vertexai_integration import VertexAIIntegration
            #     self.integration = VertexAIIntegration(config)
            
            self.is_setup = True
            logger.info(f"CommonOrchestratorCallTool setup complete")
            
        except Exception as e:
            logger.error(f"Error setting up CommonOrchestratorCallTool: {str(e)}")
            raise
    
    async def run(
        self,
        query: str,
        trace: Optional[Dict[str, Any]] = None,
        next_trace: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Execute the ReAct orchestration loop.
        Iteratively calls the LLM and executes tools until convergence.
        
        Args:
            query: The user's query to process
            trace: Tracing information for debugging
            next_trace: Next trace level for nested calls
        
        Returns:
            The final response from the LLM
        """
        try:
            if not self.is_setup:
                raise RuntimeError("Orchestrator not properly initialized. Call setup() first.")
            
            logger.info(f"Starting orchestration loop for query: {query[:100]}...")
            
            # Initialize messages with the user query
            self.chat_history = [
                {"role": "user", "content": query}
            ]
            
            iteration = 0
            max_iterations = self.config.max_iterations
            final_response = None
            
            # ReAct loop: iterate until convergence or max iterations
            while iteration < max_iterations:
                iteration += 1
                logger.debug(f"Orchestration iteration {iteration}/{max_iterations}")
                
                # Step A5: Token Management and Parallel Chat History Summarization
                # Check token count and summarize if necessary
                await self._manage_token_count()
                
                # Call LLM with current messages and tool definitions
                try:
                    llm_response = await self._call_llm(
                        messages=self.chat_history,
                        tools=self._get_tool_definitions()
                    )
                except Exception as llm_error:
                    logger.error(f"Error calling LLM: {str(llm_error)}")
                    self.chat_history.append({
                        "role": "assistant",
                        "content": f"Error: Failed to process query due to LLM error: {str(llm_error)}"
                    })
                    break
                
                # Parse LLM response
                assistant_message = {
                    "role": "assistant",
                    "content": llm_response.get("content", "")
                }
                
                # Check if LLM wants to use tools
                tool_calls = llm_response.get("tool_calls", [])
                
                if tool_calls:
                    # Add assistant message to history
                    assistant_message["tool_calls"] = tool_calls
                    self.chat_history.append(assistant_message)
                    
                    logger.debug(f"LLM requested {len(tool_calls)} tool calls")
                    
                    # Execute each tool call
                    for tool_call in tool_calls:
                        tool_result = await self._execute_tool_call(
                            tool_name=tool_call.get("name"),
                            arguments=tool_call.get("arguments", {}),
                            tool_call_id=tool_call.get("id")
                        )
                        
                        # Add tool result to history
                        self.chat_history.append(tool_result)
                else:
                    # No tool calls - LLM has provided final answer
                    self.chat_history.append(assistant_message)
                    final_response = llm_response.get("content", "")
                    logger.info(f"Orchestration converged after {iteration} iterations")
                    break
            
            # Handle max iterations reached
            if final_response is None:
                logger.warning(f"Max iterations ({max_iterations}) reached without convergence")
                final_response = "Unable to complete the task within the maximum number of iterations. " \
                                "Please try a simpler query or break down your question into smaller parts."
                self.chat_history.append({
                    "role": "system",
                    "content": final_response
                })
            
            logger.info(f"Orchestration complete. Final response length: {len(final_response)}")
            return final_response
            
        except Exception as e:
            logger.error(f"Error in orchestration loop: {str(e)}")
            raise
    
    async def _call_llm(
        self,
        messages: List[Dict[str, Any]],
        tools: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Call the LLM with the current messages and tool definitions.
        
        Args:
            messages: Chat history messages
            tools: Tool definitions for the LLM
        
        Returns:
            LLM response with content and optional tool_calls
        """
        try:
            # TODO: Implement actual LLM call via self.integration
            # response = await self.integration.call(
            #     messages=messages,
            #     tools=tools,
            #     temperature=self.config.temperature,
            #     max_tokens=self.config.max_tokens
            # )
            # return response
            
            logger.debug(f"Calling LLM with {len(messages)} messages and {len(tools)} tools")
            
            # Placeholder response
            return {
                "content": "Placeholder LLM response",
                "tool_calls": []
            }
        except Exception as e:
            logger.error(f"Error calling LLM: {str(e)}")
            raise
    
    async def _execute_tool_call(
        self,
        tool_name: str,
        arguments: Dict[str, Any],
        tool_call_id: str
    ) -> Dict[str, Any]:
        """
        Execute a single tool call and wrap the result.
        
        Args:
            tool_name: Name of the tool to execute
            arguments: Arguments to pass to the tool
            tool_call_id: Unique ID for this tool call
        
        Returns:
            Tool result wrapped in the correct schema
        """
        try:
            if tool_name not in self.tools:
                error_msg = f"Tool '{tool_name}' not found in registered tools"
                logger.error(error_msg)
                return {
                    "role": "tool",
                    "tool_call_id": tool_call_id,
                    "content": f"Error: {error_msg}"
                }
            
            tool = self.tools[tool_name]
            logger.debug(f"Executing tool: {tool_name} with arguments: {arguments}")
            
            # Execute the tool
            try:
                result = await tool.run(**arguments)
            except Exception as tool_error:
                logger.error(f"Error executing tool {tool_name}: {str(tool_error)}")
                result = f"Error executing tool: {str(tool_error)}"
            
            # Wrap result in tool message schema
            return {
                "role": "tool",
                "tool_call_id": tool_call_id,
                "content": str(result)
            }
            
        except Exception as e:
            logger.error(f"Error in tool execution wrapper: {str(e)}")
            return {
                "role": "tool",
                "tool_call_id": tool_call_id,
                "content": f"Error: {str(e)}"
            }
    
    async def _manage_token_count(self) -> None:
        """
        Monitor token count and trigger summarization if necessary.
        This method is called before each LLM API call to ensure messages
        stay within token limits while preserving recent context.
        """
        try:
            if self.token_manager is None:
                return
            
            # Get current token count
            current_tokens = self.token_manager.get_token_count(self.chat_history)
            logger.debug(f"Current token count: {current_tokens}/{self.token_manager.max_tokens}")
            
            # Check if summarization is needed
            if current_tokens > self.token_manager.max_tokens:
                logger.info(f"Token limit exceeded ({current_tokens} > {self.token_manager.max_tokens}). Triggering summarization.")
                
                # Find safe summarization boundaries
                start_idx, end_idx = self.token_manager.find_safe_summary_bounds(self.chat_history)
                
                if start_idx < end_idx:
                    # Extract messages to summarize
                    messages_to_summarize = self.chat_history[start_idx:end_idx]
                    
                    # Perform parallel summarization
                    summary = await self.token_manager.parallel_summarize(messages_to_summarize)
                    
                    if summary:
                        # Replace original messages with summary
                        summary_message = {
                            "role": "system",
                            "content": f"Summary of previous conversation:\n{summary}"
                        }
                        
                        # Keep messages after end_idx and prepend summary
                        self.chat_history = [summary_message] + self.chat_history[end_idx:]
                        
                        new_tokens = self.token_manager.get_token_count(self.chat_history)
                        logger.info(f"Summarization complete. Token count reduced: {current_tokens} -> {new_tokens}")
                    else:
                        logger.warning(f"Summarization failed. Proceeding with uncompressed history.")
                else:
                    logger.debug(f"No safe summarization bounds found. Proceeding with uncompressed history.")
        
        except Exception as e:
            logger.error(f"Error in token management: {str(e)}")
            # Don't halt execution on token management errors
            pass
    
    def _get_tool_definitions(self) -> List[Dict[str, Any]]:
        """
        Get tool definitions for the LLM.
        
        Returns:
            List of tool definition dictionaries
        """
        tool_defs = []
        for tool_name, tool in self.tools.items():
            tool_defs.append(tool.get_tool_definition())
        return tool_defs
