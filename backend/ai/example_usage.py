"""
Example usage of the AI Optimizer for the Mini SDL Platform.
This demonstrates how to integrate the AIOptimizer with the API endpoints.
"""

from decimal import Decimal
from typing import List
from sqlalchemy.orm import Session

from optimizer import AIOptimizer, OptimizationError, InsufficientDataError
from data.models import OptimizationObjective, OptimizationSuggestionCreate


def create_optimization_endpoint_handler(db_session: Session) -> List[dict]:
    """
    Example handler for GET /optimization/suggestions endpoint.
    
    Args:
        db_session: Database session
        
    Returns:
        List[dict]: JSON-serializable optimization suggestions
    """
    try:
        # Initialize the AI optimizer
        optimizer = AIOptimizer(
            parameter_bounds=(-100.0, 100.0),
            min_data_points=3,
            n_calls=50,
            random_state=42
        )
        
        # Generate suggestions for maximizing results
        suggestions = optimizer.suggest_parameters(
            db_session=db_session,
            objective=OptimizationObjective.MAXIMIZE,
            n_suggestions=3
        )
        
        # Convert to JSON-serializable format
        result = []
        for suggestion in suggestions:
            result.append({
                'suggested_k': float(suggestion.suggested_k),
                'confidence_score': float(suggestion.confidence_score),
                'expected_result': float(suggestion.expected_result),
                'reasoning': suggestion.reasoning,
                'objective': suggestion.objective.value
            })
        
        return result
        
    except InsufficientDataError as e:
        # Return empty list or error message for insufficient data
        return {
            'error': 'insufficient_data',
            'message': str(e),
            'suggestions': []
        }
    
    except OptimizationError as e:
        # Return error for optimization failures
        return {
            'error': 'optimization_failed',
            'message': str(e),
            'suggestions': []
        }


def update_model_endpoint_handler(db_session: Session) -> dict:
    """
    Example handler for POST /optimization/update-model endpoint.
    
    Args:
        db_session: Database session
        
    Returns:
        dict: Model update status
    """
    try:
        # Initialize the AI optimizer
        optimizer = AIOptimizer(
            parameter_bounds=(-100.0, 100.0),
            min_data_points=3,
            random_state=42
        )
        
        # Update the model with latest data
        update_result = optimizer.update_model(db_session)
        
        return {
            'status': 'success',
            'update_info': update_result
        }
        
    except OptimizationError as e:
        return {
            'status': 'error',
            'message': str(e)
        }


def get_model_info_endpoint_handler() -> dict:
    """
    Example handler for GET /optimization/model-info endpoint.
    
    Returns:
        dict: Model configuration and statistics
    """
    # Initialize the AI optimizer
    optimizer = AIOptimizer(
        parameter_bounds=(-100.0, 100.0),
        min_data_points=3,
        n_calls=50,
        random_state=42
    )
    
    # Get model information
    model_info = optimizer.get_model_info()
    
    return {
        'status': 'success',
        'model_info': model_info
    }


# Example FastAPI endpoint implementations
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from data.database import get_db

router = APIRouter(prefix="/optimization", tags=["optimization"])

@router.get("/suggestions")
async def get_optimization_suggestions(
    objective: str = "maximize",
    n_suggestions: int = 3,
    db: Session = Depends(get_db)
):
    '''Get AI-generated parameter suggestions.'''
    try:
        objective_enum = OptimizationObjective.MAXIMIZE if objective.lower() == "maximize" else OptimizationObjective.MINIMIZE
        
        optimizer = AIOptimizer()
        suggestions = optimizer.suggest_parameters(
            db_session=db,
            objective=objective_enum,
            n_suggestions=n_suggestions
        )
        
        return {
            "suggestions": [
                {
                    "suggested_k": float(s.suggested_k),
                    "confidence_score": float(s.confidence_score),
                    "expected_result": float(s.expected_result),
                    "reasoning": s.reasoning,
                    "objective": s.objective.value
                }
                for s in suggestions
            ]
        }
        
    except InsufficientDataError:
        raise HTTPException(
            status_code=400,
            detail="Insufficient historical data for optimization. Need at least 3 completed experiments."
        )
    except OptimizationError as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/update-model")
async def update_optimization_model(db: Session = Depends(get_db)):
    '''Update the optimization model with latest experiment data.'''
    try:
        optimizer = AIOptimizer()
        result = optimizer.update_model(db)
        return {"status": "success", "update_info": result}
    except OptimizationError as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/model-info")
async def get_model_info():
    '''Get optimization model configuration and statistics.'''
    optimizer = AIOptimizer()
    return {"model_info": optimizer.get_model_info()}
"""


if __name__ == "__main__":
    # Example usage without database
    print("AI Optimizer Example Usage")
    print("=" * 40)
    
    # Create optimizer
    optimizer = AIOptimizer(
        parameter_bounds=(-10.0, 10.0),
        min_data_points=3,
        n_calls=20,
        random_state=42
    )
    
    # Get model info
    info = optimizer.get_model_info()
    print(f"Model Info: {info}")
    
    # Get optimization history (initially empty)
    history = optimizer.get_optimization_history()
    print(f"Optimization History Length: {len(history)}")
    
    print("\nTo use with real data, provide a database session with experiment results.")