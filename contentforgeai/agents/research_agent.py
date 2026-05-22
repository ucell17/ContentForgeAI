"""Research Agent for ContentForgeAI.

Handles gathering source material, trending topics, competitor analysis,
and building a knowledge base for content generation.
"""

from __future__ import annotations

import re
import hashlib
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from contentforgeai.agents.base_agent import BaseAgent, AgentError, AgentValidationError
from contentforgeai.models.content import Source, SourceType, ContentRequest
from contentforgeai.models.task import Task, TaskType


class ResearchAgent(BaseAgent):
    """Agent responsible for content research and source gathering.

    This agent:
    - Searches for relevant sources on the given topic
    - Evaluates source credibility and relevance
    - Extracts key information and excerpts
    - Identifies trending angles and competitor content
    - Builds a structured research brief
    """

    def __init__(self, name: str = "ResearchAgent", config: Optional[Dict] = None):
        super().__init__(name=name, config=config)
        self._sources_cache: Dict[str, Source] = {}
        self._search_history: List[Dict[str, Any]] = []
        self._topic_keywords: List[str] = []
        self._max_sources: int = 20
        self._min_credibility: float = 0.3

    def _get_task_type(self) -> TaskType:
        return TaskType.RESEARCH

    def _on_initialize(self) -> None:
        """Initialize research agent resources."""
        self._max_sources = self._config.get("max_sources", 20)
        self._min_credibility = self._config.get("min_credibility", 0.3)

    def validate_input(self, task: Task) -> List[str]:
        """Validate research task input."""
        errors = super().validate_input(task)
        if not task.input_data.get("topic"):
            errors.append("Missing required field: 'topic'")
        return errors

    def _execute(self, task: Task) -> Task:
        """Execute the research pipeline.

        Steps:
        1. Extract and expand topic keywords
        2. Search for sources across different types
        3. Evaluate and rank sources
        4. Extract key excerpts and insights
        5. Build research brief
        """
        topic = task.input_data["topic"]
        content_type = task.input_data.get("content_type", "blog_post")
        keywords = task.input_data.get("keywords", [])
        num_sources = task.input_data.get("num_sources", self._max_sources)

        self._logger.info(f"Starting research on: {topic}")

        # Step 1: Expand keywords
        self.update_progress(task, 10)
        expanded_keywords = self._expand_keywords(topic, keywords)
        self._topic_keywords = expanded_keywords

        # Step 2: Search for sources
        self.update_progress(task, 25)
        sources = self._search_sources(topic, expanded_keywords, num_sources)

        # Step 3: Evaluate sources
        self.update_progress(task, 50)
        evaluated_sources = self._evaluate_sources(sources)

        # Step 4: Extract excerpts
        self.update_progress(task, 70)
        enriched_sources = self._extract_excerpts(evaluated_sources, topic)

        # Step 5: Build research brief
        self.update_progress(task, 90)
        research_brief = self._build_research_brief(
            topic, enriched_sources, expanded_keywords, content_type
        )

        task.output_data = research_brief
        task.complete()

        self._logger.info(
            f"Research complete: {len(enriched_sources)} sources found "
            f"for '{topic}'"
        )
        return task

    def _expand_keywords(self, topic: str, additional: List[str]) -> List[str]:
        """Expand topic into related keywords.

        Args:
            topic: Main topic string.
            additional: Additional keywords from the request.

        Returns:
            Expanded keyword list.
        """
        keywords = set()
        # Extract words from topic
        topic_words = re.findall(r'\b[a-zA-Z]{3,}\b', topic.lower())
        keywords.update(topic_words)
        keywords.update(kw.lower().strip() for kw in additional if kw.strip())

        # Generate variations
        expanded = list(keywords)
        for word in list(keywords):
            # Add common suffixes/variations
            variations = [
                f"{word} trends",
                f"{word} best practices",
                f"{word} guide",
                f"how to {word}",
                f"{word} examples",
                f"{word} statistics",
                f"{word} analysis",
            ]
            expanded.extend(variations[:3])  # Limit expansions

        # Remove duplicates while preserving order
        seen = set()
        unique = []
        for kw in expanded:
            if kw not in seen:
                seen.add(kw)
                unique.append(kw)
        return unique

    def _search_sources(
        self, topic: str, keywords: List[str], max_results: int
    ) -> List[Dict[str, Any]]:
        """Search for relevant sources.

        Args:
            topic: Main topic.
            keywords: Search keywords.
            max_results: Maximum sources to return.

        Returns:
            List of raw source data.
        """
        sources = []
        source_types = [
            SourceType.NEWS,
            SourceType.ACADEMIC,
            SourceType.BLOG,
            SourceType.INDUSTRY_REPORT,
            SourceType.GOVERNMENT,
        ]

        for stype in source_types:
            try:
                found = self._search_by_type(topic, keywords, stype, max_results // len(source_types))
                sources.extend(found)
                self._search_history.append({
                    "type": stype.value,
                    "query": topic,
                    "results": len(found),
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                })
            except Exception as e:
                self._logger.warning(f"Search failed for {stype.value}: {e}")

        return sources[:max_results]

    def _search_by_type(
        self,
        topic: str,
        keywords: List[str],
        source_type: SourceType,
        limit: int,
    ) -> List[Dict[str, Any]]:
        """Search for sources of a specific type.

        This is a simulated search - in production, this would connect
        to real search APIs, academic databases, news APIs, etc.
        """
        # Simulated search results
        results = []
        search_patterns = {
            SourceType.NEWS: {
                "domain_template": "news-{topic_slug}.com",
                "title_templates": [
                    "Breaking: {topic} Latest Developments",
                    "{topic}: What You Need to Know in 2024",
                    "Industry Report: {topic} Trends",
                ],
            },
            SourceType.ACADEMIC: {
                "domain_template": "journal-{topic_slug}.org",
                "title_templates": [
                    "A Study on {topic}: Comprehensive Analysis",
                    "Research Paper: Advances in {topic}",
                    "{topic}: A Systematic Review",
                ],
            },
            SourceType.BLOG: {
                "domain_template": "{topic_slug}-blog.com",
                "title_templates": [
                    "The Ultimate Guide to {topic}",
                    "10 Things to Know About {topic}",
                    "{topic} for Beginners: A Complete Guide",
                ],
            },
            SourceType.INDUSTRY_REPORT: {
                "domain_template": "{topic_slug}-industry.com",
                "title_templates": [
                    "{topic} Market Report 2024",
                    "Industry Analysis: {topic} Sector",
                    "{topic} Growth Forecast and Trends",
                ],
            },
            SourceType.GOVERNMENT: {
                "domain_template": "gov-{topic_slug}.gov",
                "title_templates": [
                    "Government Report on {topic}",
                    "{topic} Regulatory Framework",
                    "Public Policy: {topic} Guidelines",
                ],
            },
        }

        pattern = search_patterns.get(source_type, search_patterns[SourceType.BLOG])
        topic_slug = re.sub(r'[^a-z0-9]+', '-', topic.lower()).strip('-')

        for i in range(min(limit, 4)):
            title_template = pattern["title_templates"][i % len(pattern["title_templates"])]
            title = title_template.format(topic=topic)
            domain = pattern["domain_template"].format(topic_slug=topic_slug)

            results.append({
                "url": f"https://{domain}/article-{i + 1}",
                "title": title,
                "author": f"Author {i + 1}",
                "source_type": source_type.value,
                "published_date": datetime(2024, 1, 1 + i).isoformat(),
                "raw_content": f"This is a comprehensive article about {topic}. "
                              f"It covers various aspects including trends, analysis, "
                              f"and future predictions. Key findings suggest significant "
                              f"growth in the {topic} sector.",
            })

        return results

    def _evaluate_sources(self, sources: List[Dict[str, Any]]) -> List[Source]:
        """Evaluate and score sources for credibility and relevance.

        Args:
            sources: Raw source data.

        Returns:
            List of evaluated Source objects.
        """
        evaluated = []

        for raw in sources:
            relevance = self._calculate_relevance(raw)
            credibility = self._calculate_credibility(raw)

            if credibility < self._min_credibility:
                self._logger.debug(
                    f"Skipping low-credibility source: {raw.get('title', 'unknown')}"
                )
                continue

            source = Source(
                url=raw.get("url", ""),
                title=raw.get("title", ""),
                author=raw.get("author"),
                source_type=SourceType(raw.get("source_type", "blog")),
                relevance_score=relevance,
                credibility_score=credibility,
                excerpt=raw.get("raw_content", "")[:500],
            )

            # Cache by URL hash
            cache_key = hashlib.md5(source.url.encode()).hexdigest()
            self._sources_cache[cache_key] = source
            evaluated.append(source)

        # Sort by overall score
        evaluated.sort(key=lambda s: s.overall_score, reverse=True)
        return evaluated

    def _calculate_relevance(self, source: Dict[str, Any]) -> float:
        """Calculate relevance score for a source.

        Args:
            source: Raw source data.

        Returns:
            Relevance score between 0 and 1.
        """
        score = 0.5  # Base score
        title = source.get("title", "").lower()
        content = source.get("raw_content", "").lower()

        # Check keyword matches
        matches = 0
        for kw in self._topic_keywords:
            if kw in title:
                matches += 2  # Title match worth more
            if kw in content:
                matches += 1

        # Normalize keyword score
        max_possible = len(self._topic_keywords) * 3
        if max_possible > 0:
            keyword_score = min(matches / max_possible, 1.0)
            score = 0.4 + (keyword_score * 0.6)

        return round(min(score, 1.0), 3)

    def _calculate_credibility(self, source: Dict[str, Any]) -> float:
        """Calculate credibility score for a source.

        Args:
            source: Raw source data.

        Returns:
            Credibility score between 0 and 1.
        """
        score = 0.5
        url = source.get("url", "")
        source_type = source.get("source_type", "blog")

        # Type-based scoring
        type_scores = {
            "academic": 0.9,
            "government": 0.85,
            "industry_report": 0.8,
            "news": 0.7,
            "blog": 0.5,
            "social_media": 0.3,
        }
        score = type_scores.get(source_type, 0.5)

        # Domain analysis
        try:
            parsed = urlparse(url)
            domain = parsed.netloc.lower()

            # Boost for known credible domains
            credible_indicators = [".edu", ".gov", ".org"]
            if any(ind in domain for ind in credible_indicators):
                score = min(score + 0.1, 1.0)

            # Penalize suspicious patterns
            suspicious = ["spam", "click", "free", "download"]
            if any(s in domain for s in suspicious):
                score = max(score - 0.3, 0.0)
        except Exception:
            pass

        # Author presence
        if source.get("author"):
            score = min(score + 0.05, 1.0)

        # Date recency (prefer recent)
        if source.get("published_date"):
            try:
                pub_date = datetime.fromisoformat(source["published_date"])
                if pub_date.year >= 2023:
                    score = min(score + 0.05, 1.0)
            except (ValueError, TypeError):
                pass

        return round(min(score, 1.0), 3)

    def _extract_excerpts(
        self, sources: List[Source], topic: str
    ) -> List[Source]:
        """Extract relevant excerpts from source content.

        Args:
            sources: Evaluated source objects.
            topic: Main topic for relevance filtering.

        Returns:
            Sources with updated excerpts.
        """
        for source in sources:
            if source.excerpt:
                # Take first 300 chars as excerpt, ending at sentence boundary
                excerpt = source.excerpt[:300]
                last_period = excerpt.rfind(".")
                if last_period > 100:
                    source.excerpt = excerpt[: last_period + 1]
                else:
                    source.excerpt = excerpt + "..."

        return sources

    def _build_research_brief(
        self,
        topic: str,
        sources: List[Source],
        keywords: List[str],
        content_type: str,
    ) -> Dict[str, Any]:
        """Build a comprehensive research brief.

        Args:
            topic: Main topic.
            sources: Evaluated sources.
            keywords: Expanded keywords.
            content_type: Type of content being created.

        Returns:
            Research brief dictionary.
        """
        # Calculate average scores
        avg_relevance = (
            sum(s.relevance_score for s in sources) / len(sources)
            if sources
            else 0.0
        )
        avg_credibility = (
            sum(s.credibility_score for s in sources) / len(sources)
            if sources
            else 0.0
        )

        # Group sources by type
        sources_by_type: Dict[str, int] = {}
        for source in sources:
            stype = source.source_type.value if hasattr(source.source_type, 'value') else str(source.source_type)
            sources_by_type[stype] = sources_by_type.get(stype, 0) + 1

        # Generate suggested angles
        suggested_angles = self._generate_angles(topic, keywords, sources)

        # Build brief
        brief = {
            "topic": topic,
            "content_type": content_type,
            "sources_count": len(sources),
            "sources": [s.to_dict() for s in sources],
            "keywords": keywords[:20],  # Top 20 keywords
            "source_quality": {
                "avg_relevance": round(avg_relevance, 3),
                "avg_credibility": round(avg_credibility, 3),
                "total_sources": len(sources),
                "by_type": sources_by_type,
            },
            "suggested_angles": suggested_angles,
            "key_findings": self._extract_key_findings(sources, topic),
            "trending_subtopics": self._identify_trends(keywords),
            "competitor_insights": self._analyze_competitors(sources),
            "research_timestamp": datetime.now(timezone.utc).isoformat(),
        }

        return brief

    def _generate_angles(
        self, topic: str, keywords: List[str], sources: List[Source]
    ) -> List[str]:
        """Generate suggested content angles.

        Args:
            topic: Main topic.
            keywords: Available keywords.
            sources: Research sources.

        Returns:
            List of suggested angles.
        """
        angles = [
            f"Comprehensive Guide to {topic}",
            f"Future of {topic}: Trends and Predictions",
            f"{topic}: Best Practices and Case Studies",
            f"How {topic} is Transforming the Industry",
            f"Common Mistakes in {topic} and How to Avoid Them",
        ]

        # Add keyword-based angles
        for kw in keywords[:5]:
            if kw != topic.lower():
                angles.append(f"The Role of {kw.title()} in {topic}")

        return angles[:8]

    def _extract_key_findings(
        self, sources: List[Source], topic: str
    ) -> List[str]:
        """Extract key findings from sources.

        Args:
            sources: Research sources.
            topic: Main topic.

        Returns:
            List of key findings.
        """
        findings = []
        for source in sources[:5]:
            if source.excerpt:
                # Extract first sentence as finding
                sentences = source.excerpt.split(".")
                if sentences:
                    finding = sentences[0].strip()
                    if len(finding) > 20:
                        findings.append(f"{finding} (Source: {source.title})")
        return findings

    def _identify_trends(self, keywords: List[str]) -> List[Dict[str, str]]:
        """Identify trending subtopics from keywords.

        Args:
            keywords: Available keywords.

        Returns:
            List of trend dictionaries.
        """
        trends = []
        trend_indicators = ["trends", "2024", "latest", "new", "emerging", "future"]
        for kw in keywords:
            if any(ind in kw.lower() for ind in trend_indicators):
                trends.append({
                    "topic": kw,
                    "relevance": "high",
                    "type": "trending",
                })
        return trends[:5]

    def _analyze_competitors(self, sources: List[Source]) -> Dict[str, Any]:
        """Analyze competitor content from sources.

        Args:
            sources: Research sources.

        Returns:
            Competitor analysis summary.
        """
        blog_sources = [
            s for s in sources
            if hasattr(s.source_type, 'value') and s.source_type.value == "blog"
        ]
        return {
            "competitor_count": len(blog_sources),
            "avg_content_quality": (
                sum(s.credibility_score for s in blog_sources)
                / max(len(blog_sources), 1)
            ),
            "top_competitors": [
                {"title": s.title, "url": s.url, "score": s.overall_score}
                for s in blog_sources[:5]
            ],
        }

    def get_search_history(self) -> List[Dict[str, Any]]:
        """Get the search history for this session."""
        return self._search_history.copy()

    def get_cached_sources(self) -> Dict[str, Source]:
        """Get all cached sources."""
        return self._sources_cache.copy()

    def clear_cache(self) -> None:
        """Clear the source cache."""
        self._sources_cache.clear()
        self._search_history.clear()
