"""Analytics models for ContentForgeAI."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import Field

from contentforgeai.models.base import BaseModel


class MetricType(str, Enum):
    """Types of metrics tracked."""
    VIEWS = "views"
    CLICKS = "clicks"
    SHARES = "shares"
    LIKES = "likes"
    COMMENTS = "comments"
    IMPRESSIONS = "impressions"
    ENGAGEMENT_RATE = "engagement_rate"
    BOUNCE_RATE = "bounce_rate"
    TIME_ON_PAGE = "time_on_page"
    CONVERSION_RATE = "conversion_rate"
    SEARCH_RANKING = "search_ranking"
    BACKLINKS = "backlinks"
    SUBSCRIBERS = "subscribers"
    REVENUE = "revenue"


class TimeGranularity(str, Enum):
    """Time granularity for metrics."""
    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    YEARLY = "yearly"


class TrendDirection(str, Enum):
    """Trend direction indicators."""
    UP = "up"
    DOWN = "down"
    STABLE = "stable"
    VOLATILE = "volatile"


class MetricPoint(BaseModel):
    """A single metric data point."""

    metric_type: MetricType = Field(description="Type of metric")
    value: float = Field(description="Metric value")
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    platform: Optional[str] = Field(
        default=None, description="Platform this metric is from"
    )
    content_id: Optional[str] = Field(
        default=None, description="Associated content ID"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata"
    )


class MetricTrend(BaseModel):
    """Trend analysis for a metric."""

    metric_type: MetricType = Field(description="Metric type")
    direction: TrendDirection = Field(description="Trend direction")
    change_percentage: float = Field(
        default=0.0, description="Percentage change"
    )
    current_value: float = Field(default=0.0, description="Current value")
    previous_value: float = Field(default=0.0, description="Previous value")
    period_days: int = Field(
        default=30, description="Period in days for comparison"
    )
    is_significant: bool = Field(
        default=False, description="Whether change is statistically significant"
    )
    insight: Optional[str] = Field(
        default=None, description="Human-readable insight"
    )


class PlatformMetrics(BaseModel):
    """Metrics for a specific platform."""

    platform: str = Field(description="Platform name")
    content_id: Optional[str] = Field(
        default=None, description="Associated content ID"
    )
    period_start: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    period_end: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    views: int = Field(default=0, ge=0, description="Total views")
    clicks: int = Field(default=0, ge=0, description="Total clicks")
    shares: int = Field(default=0, ge=0, description="Total shares")
    likes: int = Field(default=0, ge=0, description="Total likes")
    comments: int = Field(default=0, ge=0, description="Total comments")
    impressions: int = Field(default=0, ge=0, description="Total impressions")
    engagement_rate: float = Field(
        default=0.0, ge=0.0, le=1.0, description="Engagement rate"
    )
    bounce_rate: float = Field(
        default=0.0, ge=0.0, le=1.0, description="Bounce rate"
    )
    avg_time_on_page: float = Field(
        default=0.0, ge=0.0, description="Average time on page in seconds"
    )
    conversions: int = Field(default=0, ge=0, description="Total conversions")
    conversion_rate: float = Field(
        default=0.0, ge=0.0, le=1.0, description="Conversion rate"
    )
    search_ranking: Optional[int] = Field(
        default=None, description="Average search ranking"
    )
    backlinks: int = Field(default=0, ge=0, description="Number of backlinks")
    revenue: float = Field(default=0.0, ge=0.0, description="Revenue generated")
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional platform-specific data"
    )

    @property
    def total_engagement(self) -> int:
        """Calculate total engagement."""
        return self.shares + self.likes + self.comments

    @property
    def click_through_rate(self) -> float:
        """Calculate click-through rate."""
        if self.impressions == 0:
            return 0.0
        return self.clicks / self.impressions

    def calculate_engagement_rate(self) -> float:
        """Calculate and update engagement rate."""
        if self.impressions == 0:
            self.engagement_rate = 0.0
        else:
            self.engagement_rate = self.total_engagement / self.impressions
        return self.engagement_rate


class SEOReport(BaseModel):
    """SEO analysis report."""

    content_id: Optional[str] = Field(
        default=None, description="Associated content ID"
    )
    overall_score: float = Field(
        default=0.0, ge=0.0, le=100.0, description="Overall SEO score"
    )
    keyword_score: float = Field(
        default=0.0, ge=0.0, le=100.0, description="Keyword optimization score"
    )
    readability_score: float = Field(
        default=0.0, ge=0.0, le=100.0, description="Readability score"
    )
    structure_score: float = Field(
        default=0.0, ge=0.0, le=100.0, description="Content structure score"
    )
    meta_score: float = Field(
        default=0.0, ge=0.0, le=100.0, description="Meta tags score"
    )
    link_score: float = Field(
        default=0.0, ge=0.0, le=100.0, description="Internal/external links score"
    )
    target_keywords: List[str] = Field(
        default_factory=list, description="Target keywords"
    )
    keyword_density: Dict[str, float] = Field(
        default_factory=dict, description="Keyword density per keyword"
    )
    word_count: int = Field(default=0, description="Content word count")
    reading_time_minutes: int = Field(
        default=0, description="Estimated reading time"
    )
    readability_grade: Optional[str] = Field(
        default=None, description="Readability grade level"
    )
    heading_structure: Dict[str, int] = Field(
        default_factory=dict, description="Heading counts by level"
    )
    meta_title: Optional[str] = Field(
        default=None, description="Meta title"
    )
    meta_title_length: int = Field(
        default=0, description="Meta title character count"
    )
    meta_description: Optional[str] = Field(
        default=None, description="Meta description"
    )
    meta_description_length: int = Field(
        default=0, description="Meta description character count"
    )
    internal_links: int = Field(
        default=0, description="Number of internal links"
    )
    external_links: int = Field(
        default=0, description="Number of external links"
    )
    images_count: int = Field(default=0, description="Number of images")
    images_with_alt: int = Field(
        default=0, description="Number of images with alt text"
    )
    issues: List[str] = Field(
        default_factory=list, description="SEO issues found"
    )
    suggestions: List[str] = Field(
        default_factory=list, description="SEO improvement suggestions"
    )
    analyzed_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    def calculate_overall_score(self) -> float:
        """Calculate overall SEO score from component scores."""
        weights = {
            "keyword": 0.30,
            "readability": 0.20,
            "structure": 0.20,
            "meta": 0.15,
            "link": 0.15,
        }
        self.overall_score = (
            self.keyword_score * weights["keyword"]
            + self.readability_score * weights["readability"]
            + self.structure_score * weights["structure"]
            + self.meta_score * weights["meta"]
            + self.link_score * weights["link"]
        )
        return self.overall_score

    @property
    def grade(self) -> str:
        """Get letter grade for SEO score."""
        if self.overall_score >= 90:
            return "A"
        elif self.overall_score >= 80:
            return "B"
        elif self.overall_score >= 70:
            return "C"
        elif self.overall_score >= 60:
            return "D"
        return "F"

    @property
    def has_critical_issues(self) -> bool:
        """Check if there are critical SEO issues."""
        critical_keywords = ["missing", "duplicate", "too long", "too short"]
        return any(
            any(ck in issue.lower() for ck in critical_keywords)
            for issue in self.issues
        )

    def get_summary(self) -> Dict[str, Any]:
        """Get a summary of the SEO report."""
        return {
            "overall_score": round(self.overall_score, 1),
            "grade": self.grade,
            "keyword_score": round(self.keyword_score, 1),
            "readability_score": round(self.readability_score, 1),
            "structure_score": round(self.structure_score, 1),
            "meta_score": round(self.meta_score, 1),
            "link_score": round(self.link_score, 1),
            "issues_count": len(self.issues),
            "suggestions_count": len(self.suggestions),
            "has_critical_issues": self.has_critical_issues,
        }


class AnalyticsReport(BaseModel):
    """Comprehensive analytics report."""

    content_id: Optional[str] = Field(
        default=None, description="Associated content ID"
    )
    title: Optional[str] = Field(default=None, description="Content title")
    period_start: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    period_end: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    total_views: int = Field(default=0, ge=0, description="Total views")
    total_engagement: int = Field(
        default=0, ge=0, description="Total engagement actions"
    )
    unique_visitors: int = Field(
        default=0, ge=0, description="Unique visitors"
    )
    avg_time_on_page: float = Field(
        default=0.0, ge=0.0, description="Average time on page"
    )
    bounce_rate: float = Field(
        default=0.0, ge=0.0, le=1.0, description="Overall bounce rate"
    )
    conversion_rate: float = Field(
        default=0.0, ge=0.0, le=1.0, description="Overall conversion rate"
    )
    platform_metrics: List[PlatformMetrics] = Field(
        default_factory=list, description="Metrics per platform"
    )
    trends: List[MetricTrend] = Field(
        default_factory=list, description="Metric trends"
    )
    top_referrers: List[Dict[str, Any]] = Field(
        default_factory=list, description="Top traffic referrers"
    )
    audience_demographics: Dict[str, Any] = Field(
        default_factory=dict, description="Audience demographic data"
    )
    search_queries: List[Dict[str, Any]] = Field(
        default_factory=list, description="Top search queries"
    )
    projected_performance: Dict[str, Any] = Field(
        default_factory=dict, description="Projected future performance"
    )
    recommendations: List[str] = Field(
        default_factory=list, description="Improvement recommendations"
    )
    seo_report: Optional[SEOReport] = Field(
        default=None, description="Associated SEO report"
    )
    generated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    def add_platform_metrics(self, metrics: PlatformMetrics) -> None:
        """Add metrics for a platform."""
        self.platform_metrics.append(metrics)
        self.total_views += metrics.views
        self.total_engagement += metrics.total_engagement

    def add_trend(self, trend: MetricTrend) -> None:
        """Add a metric trend."""
        self.trends.append(trend)

    def add_recommendation(self, recommendation: str) -> None:
        """Add a recommendation."""
        self.recommendations.append(recommendation)

    @property
    def platform_summary(self) -> Dict[str, Dict[str, Any]]:
        """Get summary of metrics per platform."""
        summary = {}
        for pm in self.platform_metrics:
            summary[pm.platform] = {
                "views": pm.views,
                "engagement": pm.total_engagement,
                "engagement_rate": f"{pm.engagement_rate:.2%}",
                "click_through_rate": f"{pm.click_through_rate:.2%}",
            }
        return summary

    @property
    def top_trending_metrics(self) -> List[MetricTrend]:
        """Get metrics with significant positive trends."""
        return [
            t for t in self.trends
            if t.direction == TrendDirection.UP and t.is_significant
        ]

    def get_summary(self) -> Dict[str, Any]:
        """Get comprehensive report summary."""
        return {
            "content_id": self.content_id,
            "title": self.title,
            "total_views": self.total_views,
            "total_engagement": self.total_engagement,
            "unique_visitors": self.unique_visitors,
            "avg_time_on_page": f"{self.avg_time_on_page:.1f}s",
            "bounce_rate": f"{self.bounce_rate:.1%}",
            "conversion_rate": f"{self.conversion_rate:.1%}",
            "platforms_tracked": len(self.platform_metrics),
            "trends_tracked": len(self.trends),
            "recommendations": len(self.recommendations),
        }


class CompetitorAnalysis(BaseModel):
    """Competitor content analysis."""

    competitor_name: str = Field(description="Competitor name")
    competitor_url: str = Field(description="Competitor website")
    top_content: List[Dict[str, Any]] = Field(
        default_factory=list, description="Competitor's top content"
    )
    keyword_overlap: List[str] = Field(
        default_factory=list, description="Overlapping keywords"
    )
    unique_keywords: List[str] = Field(
        default_factory=list, description="Keywords unique to competitor"
    )
    content_gaps: List[str] = Field(
        default_factory=list, description="Content gaps to exploit"
    )
    avg_content_length: int = Field(
        default=0, description="Average content length"
    )
    avg_engagement: float = Field(
        default=0.0, description="Average engagement rate"
    )
    strengths: List[str] = Field(
        default_factory=list, description="Competitor strengths"
    )
    weaknesses: List[str] = Field(
        default_factory=list, description="Competitor weaknesses"
    )
    analyzed_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    @property
    def opportunity_score(self) -> float:
        """Calculate opportunity score based on gaps and weaknesses."""
        gap_score = min(len(self.content_gaps) * 10, 50)
        weakness_score = min(len(self.weaknesses) * 10, 50)
        return gap_score + weakness_score
