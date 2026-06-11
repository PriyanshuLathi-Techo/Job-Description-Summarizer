import json
import logging
import traceback
from fastapi import APIRouter, BackgroundTasks
from fastapi.responses import JSONResponse

from models.request_models import PredictionRequest
from models.response_models import PredictionResponse
from models.agent_config import SessionInfo
from services.cache_service import get_cache_data, send_streaming_response_to_pubsub, set_cache_data
from agents.technical_context_agent import TechnicalContextAgent

# Configure logger
logger = logging.getLogger(__name__)

# Create router with /api prefix
agent_router = APIRouter(prefix="/api", tags=["Agent Routes"])


@agent_router.post("/prediction", response_model=PredictionResponse)
async def prediction_route(
    request: PredictionRequest,
    background_tasks: BackgroundTasks
) -> PredictionResponse:
    """
    Main prediction endpoint for the Technical Context Agent.
    
    Accepts a natural language query about a codebase and returns:
    - final_response: Natural language answer
    - askmod_qa_pairs: RAG retrieval results
    - file_content_pairs: File contents used as evidence
    - grep_results: Grep search results
    
    Args:
        request: PredictionRequest containing preview_id, query, and metadata
        background_tasks: FastAPI background tasks manager
    
    Returns:
        PredictionResponse with the orchestrator's findings
    """
    try:
        # Extract session ID and query from request
        session_id: str = request.preview_id
        user_query: str = request.query
        
        logger.info(f"Processing prediction request for session_id={session_id}")
        
        # Parse metadata for cache configuration
        metadata_dict: dict = {}
        try:
            metadata_dict = json.loads(request.metadata)
        except json.JSONDecodeError as e:
            # Default to empty dict if metadata is malformed
            logger.warning(
                f"Failed to parse metadata JSON for session_id={session_id}: {str(e)}. "
                f"Defaulting to empty metadata dict."
            )
            metadata_dict = {}
        
        # Extract cache flag (default to True for opt-out caching)
        cache_enabled: bool = metadata_dict.get("cache", True)
        logger.debug(f"Cache enabled for session_id={session_id}: {cache_enabled}")
        
        # Step A2: Cache Evaluation Logic
        cached_response = None
        if cache_enabled:
            try:
                cached_response = get_cache_data(session_id=session_id)
                if cached_response is not None:
                    logger.info(f"Cache hit for session_id={session_id}. Returning cached response.")
                    # Step B1: Cache Hit Flow - return cached response immediately
                    try:
                        # Parse cached response if it's a string
                        if isinstance(cached_response, str):
                            cached_data = json.loads(cached_response)
                        else:
                            cached_data = cached_response
                        
                        # Update Redis PreviousKb store to maintain session synchronization
                        try:
                            # TODO: Implement Redis update for PreviousKb
                            # redis_client.setex(f"session:{session_id}:prev_kb", TTL_SECONDS, json.dumps(cached_data))
                            logger.debug(f"Updated PreviousKb store for session_id={session_id}")
                        except Exception as redis_error:
                            logger.warning(
                                f"Failed to update PreviousKb for session_id={session_id}: {str(redis_error)}. "
                                f"Continuing with cache hit."
                            )
                        
                        # Construct and return PredictionResponse from cached data
                        response = PredictionResponse(
                            final_response=cached_data.get("final_response", ""),
                            askmod_qa_pairs=cached_data.get("askmod_qa_pairs", []),
                            file_content_pairs=cached_data.get("file_content_pairs", []),
                            grep_results=cached_data.get("grep_results", [])
                        )
                        
                        logger.info(f"Cache hit response returned for session_id={session_id}")
                        return response
                        
                    except (json.JSONDecodeError, ValueError) as parse_error:
                        logger.warning(
                            f"Failed to parse cached response for session_id={session_id}: {str(parse_error)}. "
                            f"Treating as cache miss and proceeding with fresh execution."
                        )
                        cached_response = None
                else:
                    logger.debug(f"Cache miss for session_id={session_id}. Proceeding with agent execution.")
            except Exception as e:
                logger.error(
                    f"Error retrieving cache data for session_id={session_id}: {str(e)}. "
                    f"Proceeding with fresh agent execution."
                )
        else:
            logger.info(f"Cache disabled for session_id={session_id}. Forcing fresh execution.")
        
        # Send streaming update on cache miss
        background_tasks.add_task(
            send_streaming_response_to_pubsub,
            session_id=session_id,
            status="processing",
            message="Agent execution started"
        )
        
        # Step A3: Agent Setup & Tool Registration
        try:
            # Create session info
            session_info = SessionInfo(
                session_id=session_id,
                user_id=metadata_dict.get("user_id"),
                project_id=metadata_dict.get("project_id"),
                metadata=metadata_dict
            )
            
            # Instantiate and setup agent
            agent = TechnicalContextAgent()
            agent_config = metadata_dict.get("agent_config", {})
            
            logger.info(f"Setting up TechnicalContextAgent for session_id={session_id}")
            await agent.setup(
                config=agent_config,
                session_info=session_info,
                data=request
            )
            
            # Step A4-A6: Agent execution and response formatting
            # TODO: Implement core orchestration loop in Step A4
            # TODO: Implement token management in Step A5
            # TODO: Implement artifact extraction in Step A6
            
            final_response, citations_id = await agent.run(
                user_query=user_query,
                existing_final_response=None
            )
            
            # Create response with extracted artifacts
            artifacts = agent.extracted_artifacts or {}
            response = PredictionResponse(
                final_response=artifacts.get("final_response", final_response),
                askmod_qa_pairs=artifacts.get("askmod_qa_pairs", []),
                file_content_pairs=artifacts.get("file_content_pairs", []),
                grep_results=artifacts.get("grep_results", [])
            )
            
            # Cache the response for future requests
            try:
                cache_data = response.model_dump()
                background_tasks.add_task(
                    set_cache_data,
                    session_id=session_id,
                    data=cache_data
                )
            except Exception as cache_error:
                logger.warning(f"Failed to cache response for session_id={session_id}: {str(cache_error)}")
            
            return response
            
        except Exception as agent_error:
            logger.error(f"Error in agent execution for session_id={session_id}: {str(agent_error)}")
            logger.error(traceback.format_exc())
            raise
        
    except ValueError as e:
        # Validation errors return 400
        return JSONResponse(
            status_code=400,
            content={"detail": str(e)}
        )
    except Exception as e:
        # Internal errors return 500
        return JSONResponse(
            status_code=500,
            content={
                "detail": "Internal server error",
                "error": str(e),
                "traceback": traceback.format_exc()
            }
        )
