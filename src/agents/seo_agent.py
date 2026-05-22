"""SEOAgent — Search engine optimization analysis and recommendations."""
import logging
from typing import Any
logger = logging.getLogger(__name__)

class SEOAgent:
    """Analyzes and optimizes content for search engines."""
    def __init__(self, config: dict[str, Any] | None = None):
        self.config = config or {}
        self.analyses_performed = 0
        logger.info("SEOAgent initialized")

    def analyze(self, content: str, target_keyword: str) -> dict[str, Any]:
        self.analyses_performed += 1
        keyword_density = content.lower().count(target_keyword.lower()) / max(len(content.split()), 1) * 100
        has_h1 = "# " in content
        has_h2 = "## " in content
        word_count = len(content.split())
        internal_links = content.count("](")
        return {
            "keyword_density": round(keyword_density, 2),
            "has_headings": has_h1 or has_h2,
            "word_count": word_count,
            "internal_links": internal_links,
            "seo_score": self._calculate_score(keyword_density, has_h2, word_count, internal_links),
            "recommendations": self._generate_recs(keyword_density, has_h2, word_count),
        }

    def _calculate_score(self, density: float, has_headings: bool, words: int, links: int) -> float:
        score = 0.0
        if 0.5 <= density <= 2.5: score += 30
        if has_headings: score += 20
        if words >= 300: score += 25
        if links >= 2: score += 15
        if words >= 1000: score += 10
        return min(100, score)

    def _generate_recs(self, density: float, has_headings: bool, words: int) -> list[str]:
        recs = []
        if density < 0.5: recs.append("Increase keyword usage (current density too low)")
        if density > 2.5: recs.append("Reduce keyword stuffing (density too high)")
        if not has_headings: recs.append("Add H2/H3 headings for better structure")
        if words < 300: recs.append("Content too thin — aim for 800+ words")
        return recs if recs else ["SEO looks good"]

    def get_stats(self) -> dict[str, Any]:
        return {"analyses_performed": self.analyses_performed}
