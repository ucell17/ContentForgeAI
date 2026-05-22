"""Base agent class for ContentForgeAI."""

from __future__ import annotations

import logging
import time
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from contentforgeai.models.base import ConfigModel
from contentforgeai.models.task import Task, TaskStatus, TaskType


class AgentError(Exception):
    """Base exception for agent errors."""

    def __init__(self, agent_name: str, message: str, details: Optional[Dict] = None):
        self.agent_name = agent_name
        self.message = message
        self.details = details or {}
        super().__init__(f"[{agent_name}] {message}")


class AgentTimeoutError(AgentError):
    """Raised when an agent operation times out."""
    pass


class AgentValidationError(AgentError):
    """Raised when agent input validation fails."""
    pass


class BaseAgent(ABC):
    """Abstract base class for all ContentForgeAI agents.

    Each agent in the pipeline must implement this base class and provide
    concrete implementations for the execute method and task_type property.
    """

    def __init__(
        self,
        name: Optional[str] = None,
        config: Optional[Dict[str, Any]] = None,
    ):
        """Initialize the base agent.

        Args:
            name: Optional custom name for the agent.
            config: Optional configuration dictionary.
        """
        self._name = name or self.__class__.__name__
        self._config = ConfigModel()
        if config:
            self._config = self._config.merge(config)
        self._logger = logging.getLogger(f"contentforgeai.agents.{self._name}")
        self._is_initialized = False
        self._execution_count = 0
        self._total_execution_time = 0.0
        self._last_execution_time: Optional[float] = None
        self._errors: List[str] = []
        self._state: Dict[str, Any] = {}

    @property
    def name(self) -> str:
        """Get the agent name."""
        return self._name

    @property
    def task_type(self) -> TaskType:
        """Get the task type this agent handles."""
        return self._get_task_type()

    @abstractmethod
    def _get_task_type(self) -> TaskType:
        """Return the task type for this agent. Must be implemented by subclasses."""
        ...

    @property
    def is_initialized(self) -> bool:
        """Check if agent is initialized."""
        return self._is_initialized

    @property
    def execution_count(self) -> int:
        """Number of times this agent has been executed."""
        return self._execution_count

    @property
    def average_execution_time(self) -> float:
        """Average execution time in seconds."""
        if self._execution_count == 0:
            return 0.0
        return self._total_execution_time / self._execution_count

    @property
    def errors(self) -> List[str]:
        """Get list of errors from last execution."""
        return self._errors.copy()

    @property
    def config(self) -> ConfigModel:
        """Get agent configuration."""
        return self._config

    def initialize(self) -> None:
        """Initialize the agent. Called once before first execution."""
        self._logger.info(f"Initializing agent: {self._name}")
        self._on_initialize()
        self._is_initialized = True
        self._logger.info(f"Agent initialized: {self._name}")

    def _on_initialize(self) -> None:
        """Hook for subclass initialization logic."""
        pass

    def validate_input(self, task: Task) -> List[str]:
        """Validate task input data.

        Args:
            task: The task to validate.

        Returns:
            List of validation error messages (empty if valid).
        """
        errors = []
        if not task.input_data:
            errors.append("Task input data is empty")
        return errors

    def execute(self, task: Task) -> Task:
        """Execute the agent's task.

        Args:
            task: The task to execute.

        Returns:
            Updated task with results.
        """
        if not self._is_initialized:
            self.initialize()

        self._errors = []
        self._logger.info(f"Executing task: {task.task_type.value} ({task.id})")

        # Validate input
        validation_errors = self.validate_input(task)
        if validation_errors:
            self._errors = validation_errors
            task.fail(f"Validation failed: {'; '.join(validation_errors)}")
            return task

        task.start()
        start_time = time.time()

        try:
            result = self._execute(task)
            elapsed = time.time() - start_time
            self._execution_count += 1
            self._total_execution_time += elapsed
            self._last_execution_time = elapsed
            self._logger.info(
                f"Task completed in {elapsed:.2f}s: {task.task_type.value}"
            )
            return result
        except AgentTimeoutError as e:
            task.fail(f"Timeout: {e.message}")
            self._errors.append(str(e))
            self._logger.error(f"Task timed out: {e}")
            return task
        except AgentError as e:
            task.fail(str(e))
            self._errors.append(str(e))
            self._logger.error(f"Agent error: {e}")
            return task
        except Exception as e:
            error_msg = f"Unexpected error in {self._name}: {str(e)}"
            task.fail(error_msg)
            self._errors.append(error_msg)
            self._logger.exception(f"Unexpected error: {e}")
            return task

    @abstractmethod
    def _execute(self, task: Task) -> Task:
        """Implement the actual execution logic. Must be overridden.

        Args:
            task: The task to execute.

        Returns:
            Updated task with results.
        """
        ...

    def update_progress(self, task: Task, progress: float) -> None:
        """Update task progress and log it.

        Args:
            task: The task being executed.
            progress: Progress percentage (0-100).
        """
        task.update_progress(progress)
        self._logger.debug(
            f"Task {task.id} progress: {progress:.1f}%"
        )

    def get_state(self, key: str, default: Any = None) -> Any:
        """Get a value from agent state."""
        return self._state.get(key, default)

    def set_state(self, key: str, value: Any) -> None:
        """Set a value in agent state."""
        self._state[key] = value

    def clear_state(self) -> None:
        """Clear all agent state."""
        self._state.clear()

    def get_health_status(self) -> Dict[str, Any]:
        """Get agent health status.

        Returns:
            Dictionary with health information.
        """
        return {
            "name": self._name,
            "status": "healthy" if self._is_initialized else "uninitialized",
            "initialized": self._is_initialized,
            "execution_count": self._execution_count,
            "avg_execution_time": round(self.average_execution_time, 3),
            "last_execution_time": (
                round(self._last_execution_time, 3)
                if self._last_execution_time
                else None
            ),
            "error_count": len(self._errors),
            "state_keys": list(self._state.keys()),
        }

    def reset(self) -> None:
        """Reset agent state for a fresh run."""
        self._execution_count = 0
        self._total_execution_time = 0.0
        self._last_execution_time = None
        self._errors = []
        self._state.clear()
        self._logger.info(f"Agent reset: {self._name}")

    def __repr__(self) -> str:
        return (
            f"<{self.__class__.__name__}(name='{self._name}', "
            f"initialized={self._is_initialized}, "
            f"executions={self._execution_count})>"
        )
