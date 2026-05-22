"""
WritingAgent — AI-powered content generation with style adaptation.
Generates articles, blog posts, social media content, and reports
with configurable tone, length, and formatting style.
"""
import logging
import time
from dataclasses import dataclass, field
from typing import Any
logger = logging.getLogger(__name__)

@dataclass
class ContentPiece:
    content_id: str
    title: str
    body: str
    content_type: str
    word_count: int
    readability_score: float
    seo_score: float
    tone: str
    tags: list[str] = field(default_factory=list)
    created_at: float = field(default_factory=time.time)

class WritingAgent:
    """Generates high-quality content in various formats and styles."""
    CONTENT_TYPES = ["article", "blog_post", "social_media", "report", "newsletter", "press_release"]
    TONES = ["professional", "casual", "technical", "persuasive", "informative", "entertaining"]
    MIN_READABILITY = 60.0

    def __init__(self, config: dict[str, Any] | None = None):
        self.config = config or {}
        self.pieces_generated = 0
        self.total_words = 0
        logger.info("WritingAgent initialized")

    def write(self, topic: str, content_type: str = "article", tone: str = "professional",
              target_words: int = 1000, research_brief: dict[str, Any] | None = None) -> ContentPiece:
        """Generate a content piece based on parameters."""
        self.pieces_generated += 1
        content_id = f"CONTENT-{self.pieces_generated:06d}"
        body = self._generate_content(topic, content_type, tone, target_words, research_brief)
        title = self._generate_title(topic, content_type)
        word_count = len(body.split())
        self.total_words += word_count
        return ContentPiece(
            content_id=content_id, title=title, body=body,
            content_type=content_type, word_count=word_count,
            readability_score=self._calculate_readability(body),
            seo_score=self._calculate_seo(body, topic), tone=tone,
            tags=self._generate_tags(topic, content_type),
        )

    def _generate_content(self, topic: str, content_type: str, tone: str,
                           target_words: int, research: dict | None) -> str:
        sections = self._plan_sections(content_type, target_words)
        parts = []
        for section in sections:
            parts.append(f"## {section}\n\n[Content for {section} about {topic}]\n")
        return "\n".join(parts)

    def _plan_sections(self, content_type: str, target_words: int) -> list[str]:
        if content_type == "article":
            return ["Introduction", "Background", "Key Analysis", "Implications", "Conclusion"]
        elif content_type == "blog_post":
            return ["Hook", "Problem", "Solution", "Call to Action"]
        elif content_type == "report":
            return ["Executive Summary", "Methodology", "Findings", "Analysis", "Recommendations", "Appendix"]
        return ["Introduction", "Main Content", "Conclusion"]

    def _generate_title(self, topic: str, content_type: str) -> str:
        return f"{topic}: A Comprehensive {content_type.replace('_', ' ').title()}"

    def _calculate_readability(self, text: str) -> float:
        words = text.split()
        if not words:
            return 0.0
        avg_word_len = sum(len(w) for w in words) / len(words)
        sentences = text.count(".") + text.count("!") + text.count("?")
        avg_sentence_len = len(words) / max(sentences, 1)
        score = 100 - (avg_word_len * 3 + avg_sentence_len * 1.5)
        return max(0, min(100, score))

    def _calculate_seo(self, text: str, topic: str) -> float:
        score = 0.0
        if topic.lower() in text.lower(): score += 30
        if len(text) > 300: score += 20
        if "##" in text: score += 15
        if len(text.split()) > 500: score += 20
        if text.count("##") >= 3: score += 15
        return min(100, score)

    def _generate_tags(self, topic: str, content_type: str) -> list[str]:
        return [topic.lower().replace(" ", "-"), content_type, "ai-generated"]

    def get_stats(self) -> dict[str, Any]:
        return {"pieces_generated": self.pieces_generated, "total_words": self.total_words}
