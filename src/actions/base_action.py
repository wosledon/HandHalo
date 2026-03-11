"""Base action class."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, Optional


@dataclass
class ActionResult:
    """Result of an action execution."""
    success: bool
    message: str = ""
    data: Any = None


class BaseAction(ABC):
    """Base class for all actions."""
    
    def __init__(self, name: str, params: Optional[Dict] = None):
        self.name = name
        self.params = params or {}
        self.last_execution_time = 0.0
        self.cooldown = self.params.get('cooldown', 0.0)
    
    @abstractmethod
    def execute(self, **kwargs) -> ActionResult:
        """Execute the action.
        
        Args:
            **kwargs: Additional context (hand_data, gesture_event, etc.)
            
        Returns:
            ActionResult indicating success/failure
        """
        pass
    
    def can_execute(self, current_time: float) -> bool:
        """Check if action can execute (respects cooldown)."""
        if self.cooldown <= 0:
            return True
        return (current_time - self.last_execution_time) >= self.cooldown
    
    def update_execution_time(self, timestamp: float):
        """Update last execution time."""
        self.last_execution_time = timestamp
