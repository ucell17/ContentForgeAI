"""Base data models for ContentForgeAI."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from pydantic import BaseModel as PydanticBaseModel, Field


class BaseModel(PydanticBaseModel):
    """Base model with common configuration for all ContentForgeAI models."""

    class Config:
        """Pydantic model configuration."""
        populate_by_name = True
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            uuid.UUID: lambda v: str(v),
        }
        arbitrary_types_allowed = True

    def to_dict(self) -> Dict[str, Any]:
        """Convert model to dictionary."""
        return self.model_dump()

    def to_json(self) -> str:
        """Convert model to JSON string."""
        return self.model_dump_json(indent=2)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BaseModel":
        """Create model instance from dictionary."""
        return cls.model_validate(data)

    @classmethod
    def from_json(cls, json_str: str) -> "BaseModel":
        """Create model instance from JSON string."""
        return cls.model_validate_json(json_str)


class TimestampedModel(BaseModel):
    """Model with automatic timestamp fields."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    updated_at: Optional[datetime] = Field(default=None)

    def touch(self) -> None:
        """Update the updated_at timestamp."""
        self.updated_at = datetime.now(timezone.utc)

    def update(self, **kwargs: Any) -> None:
        """Update fields and refresh timestamp."""
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
        self.touch()


class ConfigModel(BaseModel):
    """Configuration model with defaults."""

    debug: bool = Field(default=False, description="Enable debug mode")
    log_level: str = Field(default="INFO", description="Logging level")
    max_retries: int = Field(default=3, description="Maximum retry attempts")
    timeout: int = Field(default=30, description="Request timeout in seconds")
    output_dir: str = Field(
        default="output", description="Default output directory"
    )
    cache_enabled: bool = Field(default=True, description="Enable caching")
    cache_ttl: int = Field(
        default=3600, description="Cache TTL in seconds"
    )

    def get(self, key: str, default: Any = None) -> Any:
        """Get a config value by key."""
        return getattr(self, key, default)

    def merge(self, other: Dict[str, Any]) -> "ConfigModel":
        """Merge another config dict into this config."""
        current = self.to_dict()
        current.update(other)
        return self.__class__(**current)


class APIKeyConfig(BaseModel):
    """API key configuration."""

    twitter_api_key: Optional[str] = Field(default=None, alias="TWITTER_API_KEY")
    twitter_api_secret: Optional[str] = Field(
        default=None, alias="TWITTER_API_SECRET"
    )
    twitter_access_token: Optional[str] = Field(
        default=None, alias="TWITTER_ACCESS_TOKEN"
    )
    twitter_access_secret: Optional[str] = Field(
        default=None, alias="TWITTER_ACCESS_SECRET"
    )
    wordpress_url: Optional[str] = Field(default=None, alias="WORDPRESS_URL")
    wordpress_username: Optional[str] = Field(
        default=None, alias="WORDPRESS_USERNAME"
    )
    wordpress_password: Optional[str] = Field(
        default=None, alias="WORDPRESS_PASSWORD"
    )
    medium_token: Optional[str] = Field(default=None, alias="MEDIUM_TOKEN")

    def is_platform_configured(self, platform: str) -> bool:
        """Check if a platform has all required credentials."""
        platform_checks = {
            "twitter": [
                self.twitter_api_key,
                self.twitter_api_secret,
                self.twitter_access_token,
                self.twitter_access_secret,
            ],
            "wordpress": [
                self.wordpress_url,
                self.wordpress_username,
                self.wordpress_password,
            ],
            "medium": [self.medium_token],
        }
        checks = platform_checks.get(platform, [])
        return all(check is not None and check.strip() for check in checks)

    def get_configured_platforms(self) -> list[str]:
        """Get list of platforms that have all credentials configured."""
        platforms = []
        for platform in ["twitter", "wordpress", "medium"]:
            if self.is_platform_configured(platform):
                platforms.append(platform)
        return platforms


class ErrorDetail(BaseModel):
    """Detailed error information."""

    code: str = Field(description="Error code")
    message: str = Field(description="Human-readable error message")
    details: Optional[Dict[str, Any]] = Field(
        default=None, description="Additional error details"
    )
    agent: Optional[str] = Field(
        default=None, description="Agent that generated the error"
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    def __str__(self) -> str:
        prefix = f"[{self.agent}] " if self.agent else ""
        return f"{prefix}{self.code}: {self.message}"


class HealthCheck(BaseModel):
    """System health check result."""

    status: str = Field(description="Overall health status")
    version: str = Field(description="System version")
    agents: Dict[str, str] = Field(
        default_factory=dict, description="Agent health status map"
    )
    connectors: Dict[str, str] = Field(
        default_factory=dict, description="Connector health status map"
    )
    uptime: float = Field(default=0.0, description="System uptime in seconds")
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    @property
    def is_healthy(self) -> bool:
        """Check if all components are healthy."""
        all_statuses = list(self.agents.values()) + list(
            self.connectors.values()
        )
        return all(s == "healthy" for s in all_statuses)
