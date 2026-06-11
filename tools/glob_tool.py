import logging
from typing import Any, Dict
from tools.base_tool import ToolBase

logger = logging.getLogger(__name__)


class GlobPatternSearchTool(ToolBase):
    """
    Tool for finding files using glob patterns.
    Allows the orchestrator to discover files matching specific naming patterns.
    """
    
    def __init__(self):
        super().__init__(
            name="GlobPatternSearchTool",
            description="Find files in the codebase using glob patterns"
        )
        self.file_index = None
    
    async def setup(self, config: Dict[str, Any]) -> None:
        """
        Initialize the GlobPatternSearchTool with file index.
        
        Args:
            config: Configuration dictionary containing file index settings
        """
        try:
            await super().setup(config)
            # TODO: Initialize file index from config
            # self.file_index = FileIndex(config)
            logger.info(f"GlobPatternSearchTool setup complete")
        except Exception as e:
            logger.error(f"Error setting up GlobPatternSearchTool: {str(e)}")
            raise
    
    async def run(self, query: str, **kwargs) -> str:
        """
        Execute a glob pattern search to find matching files.
        
        Args:
            query: The glob pattern to search for (e.g., '*.py', 'src/**/*.ts')
            **kwargs: Additional arguments (e.g., max_results)
        
        Returns:
            Formatted string containing matching file paths
        """
        try:
            if not self.is_setup:
                return "Error: GlobPatternSearchTool not properly initialized"
            
            pattern = query
            max_results = kwargs.get('max_results', 100)
            
            # TODO: Implement actual glob search
            # results = await self.file_index.glob_search(pattern, max_results)
            # return self._format_results(results)
            
            logger.debug(f"GlobPatternSearchTool search: {pattern}")
            return f"GlobPatternSearchTool results for pattern: {pattern}"
        except Exception as e:
            logger.error(f"Error executing GlobPatternSearchTool: {str(e)}")
            return f"Error: {str(e)}"
    
    def _format_results(self, results: list) -> str:
        """
        Format glob search results into a readable string.
        
        Args:
            results: List of matching file paths
        
        Returns:
            Formatted results string
        """
        if not results:
            return "No files matching the pattern found."
        
        formatted = f"Found {len(results)} matching files:\n"
        for i, file_path in enumerate(results[:20], 1):  # Limit to first 20
            formatted += f"{i}. {file_path}\n"
        
        if len(results) > 20:
            formatted += f"\n... and {len(results) - 20} more files"
        
        return formatted
