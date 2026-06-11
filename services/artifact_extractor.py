import logging
from typing import Any, Dict, List, Optional, Tuple
import json

logger = logging.getLogger(__name__)


class ArtifactExtractor:
    """
    Extracts structured artifacts from the orchestrator's chat history.
    Transforms raw conversation messages into structured QA pairs, file contents, and grep results.
    """
    
    @staticmethod
    def build_pairs(
        messages: List[Dict[str, Any]]
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]], str]:
        """
        Parse the chat history and extract structured artifacts.
        
        Args:
            messages: The final chat history array from the orchestrator
        
        Returns:
            Tuple of (askmod_qa_pairs, file_content_pairs, grep_results, final_response)
        """
        askmod_qa_pairs: List[Dict[str, Any]] = []
        file_content_pairs: List[Dict[str, Any]] = []
        grep_results: List[Dict[str, Any]] = []
        final_response: str = ""
        
        try:
            logger.debug(f"Extracting artifacts from {len(messages)} messages")
            
            # Iterate through messages to extract artifacts
            for i, message in enumerate(messages):
                try:
                    role = message.get("role")
                    
                    # Extract tool results
                    if role == "tool":
                        tool_call_id = message.get("tool_call_id")
                        content = message.get("content", "")
                        
                        # Try to determine tool type from context
                        # Look back to find the corresponding tool call
                        tool_name = ArtifactExtractor._find_tool_name(messages, i, tool_call_id)
                        
                        if tool_name == "AskModTool":
                            pair = ArtifactExtractor._extract_askmod_pair(content, tool_call_id)
                            if pair:
                                askmod_qa_pairs.append(pair)
                        
                        elif tool_name == "ReadFilesContentTool":
                            pair = ArtifactExtractor._extract_file_content_pair(content, tool_call_id)
                            if pair:
                                file_content_pairs.append(pair)
                        
                        elif tool_name == "GrepTool":
                            results = ArtifactExtractor._extract_grep_results(content, tool_call_id)
                            grep_results.extend(results)
                    
                    # Extract final response (last assistant message without tool_calls)
                    elif role == "assistant":
                        if "tool_calls" not in message:
                            final_response = message.get("content", "")
                
                except Exception as msg_error:
                    logger.warning(f"Error processing message {i}: {str(msg_error)}. Skipping.")
                    continue
            
            logger.info(
                f"Artifact extraction complete: "
                f"{len(askmod_qa_pairs)} QA pairs, "
                f"{len(file_content_pairs)} file contents, "
                f"{len(grep_results)} grep results"
            )
            
            return (askmod_qa_pairs, file_content_pairs, grep_results, final_response)
        
        except Exception as e:
            logger.error(f"Error in artifact extraction: {str(e)}")
            return (askmod_qa_pairs, file_content_pairs, grep_results, final_response)
    
    @staticmethod
    def _find_tool_name(
        messages: List[Dict[str, Any]],
        tool_result_idx: int,
        tool_call_id: str
    ) -> Optional[str]:
        """
        Find the tool name by looking back for the corresponding tool call.
        
        Args:
            messages: The messages array
            tool_result_idx: Index of the tool result message
            tool_call_id: The tool call ID to match
        
        Returns:
            Tool name if found, None otherwise
        """
        try:
            # Look backwards from the tool result to find the corresponding tool call
            for i in range(tool_result_idx - 1, -1, -1):
                msg = messages[i]
                if msg.get("role") == "assistant" and "tool_calls" in msg:
                    tool_calls = msg.get("tool_calls", [])
                    for tool_call in tool_calls:
                        if tool_call.get("id") == tool_call_id:
                            return tool_call.get("name")
            return None
        except Exception as e:
            logger.warning(f"Error finding tool name: {str(e)}")
            return None
    
    @staticmethod
    def _extract_askmod_pair(
        content: str,
        tool_call_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        Extract an AskMod QA pair from tool result content.
        
        Args:
            content: The tool result content
            tool_call_id: The tool call ID
        
        Returns:
            QA pair dictionary or None
        """
        try:
            # Try to parse as JSON first
            try:
                data = json.loads(content)
                return {
                    "question": data.get("question", ""),
                    "answer": data.get("answer", content),
                    "source": data.get("source"),
                    "tool_call_id": tool_call_id
                }
            except json.JSONDecodeError:
                # Fallback: treat entire content as answer
                return {
                    "question": "[Query]",
                    "answer": content,
                    "source": None,
                    "tool_call_id": tool_call_id
                }
        except Exception as e:
            logger.warning(f"Error extracting AskMod pair: {str(e)}")
            return None
    
    @staticmethod
    def _extract_file_content_pair(
        content: str,
        tool_call_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        Extract a file content pair from tool result content.
        
        Args:
            content: The tool result content
            tool_call_id: The tool call ID
        
        Returns:
            File content pair dictionary or None
        """
        try:
            # Try to parse as JSON first
            try:
                data = json.loads(content)
                return {
                    "file_path": data.get("file_path", ""),
                    "content": data.get("content", content),
                    "start_line": data.get("start_line"),
                    "end_line": data.get("end_line"),
                    "tool_call_id": tool_call_id
                }
            except json.JSONDecodeError:
                # Fallback: treat entire content as file content
                return {
                    "file_path": "[Unknown]",
                    "content": content,
                    "start_line": None,
                    "end_line": None,
                    "tool_call_id": tool_call_id
                }
        except Exception as e:
            logger.warning(f"Error extracting file content pair: {str(e)}")
            return None
    
    @staticmethod
    def _extract_grep_results(
        content: str,
        tool_call_id: str
    ) -> List[Dict[str, Any]]:
        """
        Extract grep results from tool result content.
        
        Args:
            content: The tool result content
            tool_call_id: The tool call ID
        
        Returns:
            List of grep result dictionaries
        """
        results: List[Dict[str, Any]] = []
        try:
            # Try to parse as JSON first
            try:
                data = json.loads(content)
                if isinstance(data, list):
                    for item in data:
                        results.append({
                            "file_path": item.get("file_path", ""),
                            "line_number": item.get("line_number"),
                            "matched_text": item.get("matched_text", ""),
                            "context": item.get("context"),
                            "tool_call_id": tool_call_id
                        })
                else:
                    # Single result
                    results.append({
                        "file_path": data.get("file_path", ""),
                        "line_number": data.get("line_number"),
                        "matched_text": data.get("matched_text", ""),
                        "context": data.get("context"),
                        "tool_call_id": tool_call_id
                    })
            except json.JSONDecodeError:
                # Fallback: treat entire content as a single result
                results.append({
                    "file_path": "[Unknown]",
                    "line_number": None,
                    "matched_text": content,
                    "context": None,
                    "tool_call_id": tool_call_id
                })
        except Exception as e:
            logger.warning(f"Error extracting grep results: {str(e)}")
        
        return results
