from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class ToolBase(ABC):
    """
    Abstract base class for all tools used by the orchestrator.
    Each tool must implement the setup() and run() methods.
    """
    
    def __init__(self, name: str, description: str):
        """
        Initialize the tool with name and description.
        
        Args:
            name: The name of the tool
            description: A description of what the tool does
        """
        self.name = name
        self.description = description
        self.is_setup = False
    
    async def setup(self, config: Dict[str, Any]) -> None:
        """
        Initialize the tool with configuration.
        This method is called once during agent setup.
        
        Args:
            config: Configuration dictionary for the tool
        """
        try:
            logger.debug(f"Setting up tool: {self.name}")
            self.is_setup = True
        except Exception as e:
            logger.error(f"Error setting up tool {self.name}: {str(e)}")
            raise
    
    @abstractmethod
    async def run(self, query: str, **kwargs) -> str:
        """
        Execute the tool with the given query.
        
        Args:
            query: The input query for the tool
            **kwargs: Additional arguments specific to the tool
        
        Returns:
            The tool's output as a string
        """
        pass
    
    def get_tool_definition(self) -> Dict[str, Any]:
        """
        Get the tool definition for the orchestrator.
        
        Returns:
            A dictionary containing the tool's metadata
        """
        return {
            "name": self.name,
            "description": self.description,
            "type": self.__class__.__name__
        }
