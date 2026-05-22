"""Task and pipeline models for ContentForgeAI."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import Field

from contentforgeai.models.base import BaseModel, TimestampedModel
from contentforgeai.models.content import (
    Content,
    ContentRequest,
    FactCheckResult,
    PublishResult,
    VisualPlan,
)


class TaskStatus(str, Enum):
    """Task execution status."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    CANCELLED = "cancelled"
    RETRYING = "retrying"


class TaskType(str, Enum):
    """Types of pipeline tasks."""
    RESEARCH = "research"
    WRITING = "writing"
    SEO_OPTIMIZATION = "seo_optimization"
    VISUAL_PLANNING = "visual_planning"
    FACT_CHECKING = "fact_checking"
    PUBLISHING = "publishing"
    ANALYTICS = "analytics"


class PipelineStatus(str, Enum):
    """Pipeline execution status."""
    IDLE = "idle"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    PARTIALLY_COMPLETED = "partially_completed"
    CANCELLED = "cancelled"


class TaskPriority(str, Enum):
    """Task priority levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Task(TimestampedModel):
    """Represents a pipeline task."""

    task_type: TaskType = Field(description="Type of task")
    status: TaskStatus = Field(
        default=TaskStatus.PENDING, description="Current task status"
    )
    priority: TaskPriority = Field(
        default=TaskPriority.MEDIUM, description="Task priority"
    )
    agent_name: Optional[str] = Field(
        default=None, description="Name of agent handling the task"
    )
    input_data: Dict[str, Any] = Field(
        default_factory=dict, description="Task input data"
    )
    output_data: Dict[str, Any] = Field(
        default_factory=dict, description="Task output data"
    )
    error: Optional[str] = Field(
        default=None, description="Error message if failed"
    )
    started_at: Optional[datetime] = Field(
        default=None, description="Task start time"
    )
    completed_at: Optional[datetime] = Field(
        default=None, description="Task completion time"
    )
    duration_seconds: Optional[float] = Field(
        default=None, description="Task duration in seconds"
    )
    retries: int = Field(default=0, description="Number of retries")
    max_retries: int = Field(default=3, description="Maximum retries allowed")
    dependencies: List[str] = Field(
        default_factory=list, description="Task IDs this depends on"
    )
    progress: float = Field(
        default=0.0, ge=0.0, le=100.0, description="Progress percentage"
    )
    logs: List[str] = Field(default_factory=list, description="Task logs")

    def start(self) -> None:
        """Mark task as started."""
        self.status = TaskStatus.IN_PROGRESS
        self.started_at = datetime.now(timezone.utc)
        self.progress = 0.0
        self.add_log("Task started")

    def complete(self, output: Optional[Dict[str, Any]] = None) -> None:
        """Mark task as completed."""
        self.status = TaskStatus.COMPLETED
        self.completed_at = datetime.now(timezone.utc)
        self.progress = 100.0
        if output is not None:
            self.output_data = output
        if self.started_at:
            delta = self.completed_at - self.started_at
            self.duration_seconds = delta.total_seconds()
        self.add_log("Task completed")

    def fail(self, error: str) -> None:
        """Mark task as failed."""
        self.status = TaskStatus.FAILED
        self.error = error
        self.completed_at = datetime.now(timezone.utc)
        if self.started_at:
            delta = self.completed_at - self.started_at
            self.duration_seconds = delta.total_seconds()
        self.add_log(f"Task failed: {error}")

    def skip(self, reason: str = "") -> None:
        """Mark task as skipped."""
        self.status = TaskStatus.SKIPPED
        self.completed_at = datetime.now(timezone.utc)
        self.add_log(f"Task skipped: {reason}")

    def cancel(self) -> None:
        """Cancel the task."""
        self.status = TaskStatus.CANCELLED
        self.completed_at = datetime.now(timezone.utc)
        self.add_log("Task cancelled")

    def retry(self) -> bool:
        """Attempt to retry the task."""
        if self.retries < self.max_retries:
            self.retries += 1
            self.status = TaskStatus.RETRYING
            self.error = None
            self.progress = 0.0
            self.add_log(f"Retrying task (attempt {self.retries})")
            return True
        return False

    def update_progress(self, progress: float) -> None:
        """Update task progress."""
        self.progress = min(100.0, max(0.0, progress))
        self.touch()

    def add_log(self, message: str) -> None:
        """Add a log entry."""
        timestamp = datetime.now(timezone.utc).isoformat()
        self.logs.append(f"[{timestamp}] {message}")

    @property
    def is_complete(self) -> bool:
        """Check if task is in a terminal state."""
        return self.status in (
            TaskStatus.COMPLETED,
            TaskStatus.FAILED,
            TaskStatus.SKIPPED,
            TaskStatus.CANCELLED,
        )

    @property
    def is_running(self) -> bool:
        """Check if task is currently running."""
        return self.status in (TaskStatus.IN_PROGRESS, TaskStatus.RETRYING)


class PipelineStage(BaseModel):
    """Represents a stage in the content pipeline."""

    stage_type: TaskType = Field(description="Type of stage")
    task: Optional[Task] = Field(default=None, description="Associated task")
    is_enabled: bool = Field(default=True, description="Whether stage is enabled")
    order: int = Field(default=0, description="Stage execution order")
    timeout: int = Field(
        default=300, description="Stage timeout in seconds"
    )
    required: bool = Field(
        default=True, description="Whether stage is required for pipeline success"
    )


class PipelineResult(BaseModel):
    """Complete result of a content pipeline execution."""

    request: ContentRequest = Field(description="Original content request")
    status: PipelineStatus = Field(
        default=PipelineStatus.IDLE, description="Pipeline status"
    )
    content: Optional[Content] = Field(
        default=None, description="Generated content"
    )
    visual_plan: Optional[VisualPlan] = Field(
        default=None, description="Visual content plan"
    )
    fact_check: Optional[FactCheckResult] = Field(
        default=None, description="Fact-check results"
    )
    publish_results: List[PublishResult] = Field(
        default_factory=list, description="Publishing results per platform"
    )
    seo_report: Optional[Any] = Field(
        default=None, description="SEO analysis report"
    )
    analytics_report: Optional[Any] = Field(
        default=None, description="Analytics report"
    )
    tasks: List[Task] = Field(
        default_factory=list, description="All pipeline tasks"
    )
    started_at: Optional[datetime] = Field(
        default=None, description="Pipeline start time"
    )
    completed_at: Optional[datetime] = Field(
        default=None, description="Pipeline completion time"
    )
    total_duration_seconds: Optional[float] = Field(
        default=None, description="Total pipeline duration"
    )
    errors: List[str] = Field(
        default_factory=list, description="Pipeline errors"
    )
    warnings: List[str] = Field(
        default_factory=list, description="Pipeline warnings"
    )

    @property
    def is_complete(self) -> bool:
        """Check if pipeline completed successfully."""
        return self.status == PipelineStatus.COMPLETED

    @property
    def has_errors(self) -> bool:
        """Check if pipeline has any errors."""
        return len(self.errors) > 0

    @property
    def completed_tasks(self) -> List[Task]:
        """Get all completed tasks."""
        return [t for t in self.tasks if t.status == TaskStatus.COMPLETED]

    @property
    def failed_tasks(self) -> List[Task]:
        """Get all failed tasks."""
        return [t for t in self.tasks if t.status == TaskStatus.FAILED]

    @property
    def total_tasks(self) -> int:
        """Total number of tasks."""
        return len(self.tasks)

    @property
    def success_rate(self) -> float:
        """Calculate task success rate."""
        if not self.tasks:
            return 0.0
        completed = len(self.completed_tasks)
        return completed / len(self.tasks)

    def get_task(self, task_type: TaskType) -> Optional[Task]:
        """Get task by type."""
        for task in self.tasks:
            if task.task_type == task_type:
                return task
        return None

    def add_error(self, error: str) -> None:
        """Add an error message."""
        self.errors.append(error)

    def add_warning(self, warning: str) -> None:
        """Add a warning message."""
        self.warnings.append(warning)

    def start(self) -> None:
        """Mark pipeline as started."""
        self.status = PipelineStatus.RUNNING
        self.started_at = datetime.now(timezone.utc)

    def complete(self) -> None:
        """Mark pipeline as completed."""
        self.completed_at = datetime.now(timezone.utc)
        if self.started_at:
            delta = self.completed_at - self.started_at
            self.total_duration_seconds = delta.total_seconds()
        if self.errors:
            self.status = PipelineStatus.PARTIALLY_COMPLETED
        else:
            self.status = PipelineStatus.COMPLETED

    def fail(self, error: str) -> None:
        """Mark pipeline as failed."""
        self.status = PipelineStatus.FAILED
        self.completed_at = datetime.now(timezone.utc)
        self.errors.append(error)
        if self.started_at:
            delta = self.completed_at - self.started_at
            self.total_duration_seconds = delta.total_seconds()

    def get_summary(self) -> Dict[str, Any]:
        """Get pipeline execution summary."""
        return {
            "status": self.status.value,
            "total_tasks": self.total_tasks,
            "completed_tasks": len(self.completed_tasks),
            "failed_tasks": len(self.failed_tasks),
            "success_rate": f"{self.success_rate:.1%}",
            "total_duration": self.total_duration_seconds,
            "errors": len(self.errors),
            "warnings": len(self.warnings),
            "has_content": self.content is not None,
            "word_count": self.content.word_count if self.content else 0,
        }
