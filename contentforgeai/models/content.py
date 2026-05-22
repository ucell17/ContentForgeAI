"""Content-related data models for ContentForgeAI."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import Field, field_validator

from contentforgeai.models.base import BaseModel, TimestampedModel


class ContentType(str, Enum):
    """Supported content types."""
    BLOG_POST = "blog_post"
    ARTICLE = "article"
    SOCIAL_POST = "social_post"
    NEWSLETTER = "newsletter"
    WHITEPAPER = "whitepaper"
    CASE_STUDY = "case_study"
    PRESS_RELEASE = "press_release"
    TUTORIAL = "tutorial"
    LISTICLE = "listicle"
    OPINION = "opinion"


class Tone(str, Enum):
    """Supported content tones."""
    PROFESSIONAL = "professional"
    CASUAL = "casual"
    TECHNICAL = "technical"
    FRIENDLY = "friendly"
    FORMAL = "formal"
    HUMOROUS = "humorous"
    PERSUASIVE = "persuasive"
    INFORMATIVE = "informative"
    INspirational = "inspirational"
    CONVERSATIONAL = "conversational"


class SourceType(str, Enum):
    """Types of content sources."""
    NEWS = "news"
    ACADEMIC = "academic"
    BLOG = "blog"
    SOCIAL_MEDIA = "social_media"
    GOVERNMENT = "government"
    INDUSTRY_REPORT = "industry_report"
    ENCYCLOPEDIA = "encyclopedia"
    INTERVIEW = "interview"
    PRESS_RELEASE = "press_release"
    WHITEPAPER = "whitepaper"


class Source(BaseModel):
    """Represents a content source or reference."""

    url: str = Field(description="Source URL")
    title: str = Field(description="Source title")
    author: Optional[str] = Field(default=None, description="Source author")
    source_type: SourceType = Field(
        default=SourceType.BLOG, description="Type of source"
    )
    published_date: Optional[datetime] = Field(
        default=None, description="Publication date"
    )
    relevance_score: float = Field(
        default=0.0, ge=0.0, le=1.0, description="Relevance score 0-1"
    )
    credibility_score: float = Field(
        default=0.0, ge=0.0, le=1.0, description="Credibility score 0-1"
    )
    excerpt: Optional[str] = Field(
        default=None, description="Relevant excerpt from source"
    )
    accessed_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    @field_validator("url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        """Validate URL format."""
        if not v.startswith(("http://", "https://", "www.")):
            raise ValueError("Invalid URL format")
        return v

    @property
    def overall_score(self) -> float:
        """Calculate overall source quality score."""
        return (self.relevance_score + self.credibility_score) / 2


class ContentSection(BaseModel):
    """Represents a section within a content piece."""

    heading: str = Field(description="Section heading")
    body: str = Field(description="Section body text")
    order: int = Field(ge=0, description="Section order in the content")
    word_count: int = Field(default=0, description="Word count of the section")
    subsections: List["ContentSection"] = Field(
        default_factory=list, description="Nested subsections"
    )
    keywords: List[str] = Field(
        default_factory=list, description="Keywords in this section"
    )
    image_suggestions: List[str] = Field(
        default_factory=list, description="Suggested images for section"
    )

    def calculate_word_count(self) -> int:
        """Calculate and update the word count."""
        self.word_count = len(self.body.split())
        for sub in self.subsections:
            self.word_count += sub.calculate_word_count()
        return self.word_count


class ContentRequest(BaseModel):
    """Request model for content generation."""

    topic: str = Field(description="Main topic or title for the content")
    target_audience: str = Field(
        default="general", description="Target audience"
    )
    content_type: ContentType = Field(
        default=ContentType.BLOG_POST, description="Type of content"
    )
    word_count: int = Field(
        default=1500, ge=100, le=50000, description="Target word count"
    )
    tone: Tone = Field(
        default=Tone.PROFESSIONAL, description="Content tone"
    )
    keywords: List[str] = Field(
        default_factory=list, description="Target SEO keywords"
    )
    language: str = Field(default="en", description="Content language code")
    include_outline: bool = Field(
        default=True, description="Generate outline before writing"
    )
    include_images: bool = Field(
        default=True, description="Include visual content plan"
    )
    num_sources: int = Field(
        default=10, ge=1, le=50, description="Number of research sources"
    )
    references: List[str] = Field(
        default_factory=list, description="Specific references to include"
    )
    style_guide: Optional[str] = Field(
        default=None, description="Custom style guide"
    )
    additional_instructions: Optional[str] = Field(
        default=None, description="Additional instructions for generation"
    )
    publish_platforms: List[str] = Field(
        default_factory=list, description="Platforms to publish to"
    )

    @field_validator("keywords")
    @classmethod
    def validate_keywords(cls, v: List[str]) -> List[str]:
        """Validate and clean keywords."""
        return [kw.strip().lower() for kw in v if kw.strip()]

    @field_validator("word_count")
    @classmethod
    def validate_word_count(cls, v: int) -> int:
        """Ensure word count is reasonable."""
        if v < 100:
            raise ValueError("Word count must be at least 100")
        if v > 50000:
            raise ValueError("Word count cannot exceed 50000")
        return v


class Content(TimestampedModel):
    """Represents a generated content piece."""

    title: str = Field(description="Content title")
    subtitle: Optional[str] = Field(default=None, description="Content subtitle")
    body: str = Field(description="Full content body in markdown")
    summary: Optional[str] = Field(
        default=None, description="Content summary/excerpt"
    )
    sections: List[ContentSection] = Field(
        default_factory=list, description="Structured sections"
    )
    content_type: ContentType = Field(
        default=ContentType.BLOG_POST, description="Content type"
    )
    tone: Tone = Field(default=Tone.PROFESSIONAL, description="Content tone")
    word_count: int = Field(default=0, description="Total word count")
    reading_time_minutes: int = Field(
        default=0, description="Estimated reading time in minutes"
    )
    keywords: List[str] = Field(
        default_factory=list, description="Keywords used"
    )
    tags: List[str] = Field(default_factory=list, description="Content tags")
    categories: List[str] = Field(
        default_factory=list, description="Content categories"
    )
    meta_description: Optional[str] = Field(
        default=None, description="SEO meta description"
    )
    meta_title: Optional[str] = Field(
        default=None, description="SEO meta title"
    )
    slug: Optional[str] = Field(default=None, description="URL slug")
    sources: List[Source] = Field(
        default_factory=list, description="Sources referenced"
    )
    language: str = Field(default="en", description="Content language")
    featured_image_url: Optional[str] = Field(
        default=None, description="Featured image URL"
    )
    image_alt_text: Optional[str] = Field(
        default=None, description="Featured image alt text"
    )
    status: str = Field(default="draft", description="Content status")
    author: str = Field(default="ContentForgeAI", description="Content author")
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata"
    )

    def calculate_metrics(self) -> None:
        """Calculate word count and reading time."""
        if self.body:
            self.word_count = len(self.body.split())
            self.reading_time_minutes = max(1, self.word_count // 250)

    def add_section(self, section: ContentSection) -> None:
        """Add a section and recalculate metrics."""
        self.sections.append(section)
        self.calculate_metrics()

    def get_section(self, heading: str) -> Optional[ContentSection]:
        """Find a section by heading."""
        for section in self.sections:
            if section.heading.lower() == heading.lower():
                return section
        return None

    def generate_slug(self) -> str:
        """Generate URL slug from title."""
        slug = self.title.lower()
        slug = "".join(c if c.isalnum() or c == " " else "" for c in slug)
        slug = slug.replace(" ", "-").strip("-")
        self.slug = slug
        return slug

    def generate_excerpt(self, max_length: int = 200) -> str:
        """Generate an excerpt from the content."""
        if self.summary:
            return self.summary[:max_length]
        words = self.body.split()
        excerpt = " ".join(words[:50])
        if len(excerpt) > max_length:
            excerpt = excerpt[:max_length].rsplit(" ", 1)[0] + "..."
        return excerpt

    def to_markdown(self) -> str:
        """Convert content to formatted markdown."""
        parts = []
        if self.meta_title:
            parts.append(f"<!-- SEO Title: {self.meta_title} -->")
        if self.meta_description:
            parts.append(f"<!-- Meta Description: {self.meta_description} -->")
        parts.append(f"# {self.title}")
        if self.subtitle:
            parts.append(f"## {self.subtitle}")
        parts.append("")
        parts.append(self.body)
        if self.sources:
            parts.append("\n## References\n")
            for i, source in enumerate(self.sources, 1):
                parts.append(f"{i}. [{source.title}]({source.url})")
        return "\n".join(parts)


class VisualAsset(BaseModel):
    """Represents a planned visual asset."""

    asset_type: str = Field(description="Type: image, infographic, chart, video")
    description: str = Field(description="Description of the visual")
    alt_text: str = Field(description="Alt text for accessibility")
    placement: str = Field(description="Where to place in content")
    section_index: int = Field(
        default=0, ge=0, description="Index of section to place after"
    )
    style: Optional[str] = Field(
        default=None, description="Visual style guidance"
    )
    dimensions: Optional[str] = Field(
        default=None, description="Suggested dimensions"
    )
    keywords: List[str] = Field(
        default_factory=list, description="Keywords for image search"
    )
    generated_url: Optional[str] = Field(
        default=None, description="URL if already generated"
    )
    cost_estimate: float = Field(
        default=0.0, description="Estimated cost for creation"
    )


class VisualPlan(BaseModel):
    """Visual content plan for a piece of content."""

    assets: List[VisualAsset] = Field(
        default_factory=list, description="Planned visual assets"
    )
    color_scheme: Optional[str] = Field(
        default=None, description="Suggested color scheme"
    )
    font_suggestions: Optional[str] = Field(
        default=None, description="Font recommendations"
    )
    brand_guidelines: Optional[str] = Field(
        default=None, description="Brand guidelines notes"
    )
    total_estimated_cost: float = Field(
        default=0.0, description="Total estimated cost"
    )

    def add_asset(self, asset: VisualAsset) -> None:
        """Add a visual asset to the plan."""
        self.assets.append(asset)
        self.total_estimated_cost += asset.cost_estimate

    def get_assets_for_section(self, section_index: int) -> List[VisualAsset]:
        """Get all assets planned for a specific section."""
        return [a for a in self.assets if a.section_index == section_index]

    @property
    def asset_count(self) -> int:
        """Total number of planned assets."""
        return len(self.assets)

    @property
    def asset_types(self) -> Dict[str, int]:
        """Count of each asset type."""
        types: Dict[str, int] = {}
        for asset in self.assets:
            types[asset.asset_type] = types.get(asset.asset_type, 0) + 1
        return types


class Claim(BaseModel):
    """A factual claim extracted from content."""

    text: str = Field(description="The claim text")
    source_url: Optional[str] = Field(
        default=None, description="URL where claim was found"
    )
    is_verified: bool = Field(
        default=False, description="Whether claim has been verified"
    )
    confidence: float = Field(
        default=0.0, ge=0.0, le=1.0, description="Verification confidence"
    )
    verification_source: Optional[str] = Field(
        default=None, description="Source that verified the claim"
    )
    category: Optional[str] = Field(
        default=None, description="Category of claim (statistic, fact, quote)"
    )
    needs_citation: bool = Field(
        default=True, description="Whether claim needs a citation"
    )


class FactCheckResult(BaseModel):
    """Results of fact-checking a content piece."""

    claims: List[Claim] = Field(
        default_factory=list, description="Extracted claims"
    )
    overall_accuracy: float = Field(
        default=0.0, ge=0.0, le=1.0, description="Overall accuracy score"
    )
    verified_count: int = Field(default=0, description="Number verified")
    unverified_count: int = Field(default=0, description="Number unverified")
    flagged_count: int = Field(default=0, description="Number flagged")
    total_claims: int = Field(default=0, description="Total claims found")
    issues: List[str] = Field(
        default_factory=list, description="Fact-checking issues"
    )
    suggestions: List[str] = Field(
        default_factory=list, description="Improvement suggestions"
    )
    passed: bool = Field(
        default=False, description="Whether fact-check passed threshold"
    )

    def calculate_stats(self) -> None:
        """Calculate fact-check statistics."""
        self.total_claims = len(self.claims)
        self.verified_count = sum(1 for c in self.claims if c.is_verified)
        self.unverified_count = sum(
            1 for c in self.claims if not c.is_verified and c.confidence > 0.3
        )
        self.flagged_count = sum(
            1 for c in self.claims if c.confidence < 0.3 and not c.is_verified
        )
        if self.total_claims > 0:
            self.overall_accuracy = self.verified_count / self.total_claims
        self.passed = self.overall_accuracy >= 0.8


class PublishResult(BaseModel):
    """Result of publishing content to a platform."""

    platform: str = Field(description="Platform name")
    success: bool = Field(description="Whether publish succeeded")
    url: Optional[str] = Field(default=None, description="Published URL")
    post_id: Optional[str] = Field(
        default=None, description="Platform-specific post ID"
    )
    message: Optional[str] = Field(
        default=None, description="Status message"
    )
    error: Optional[str] = Field(
        default=None, description="Error message if failed"
    )
    published_at: Optional[datetime] = Field(
        default=None, description="Publication timestamp"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Platform-specific metadata"
    )

    @property
    def is_published(self) -> bool:
        """Check if content is published."""
        return self.success and self.url is not None
