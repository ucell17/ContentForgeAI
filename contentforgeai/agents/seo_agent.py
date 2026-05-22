"""SEO Agent for ContentForgeAI.

Optimizes content for search engines with keyword analysis,
meta tag optimization, heading structure analysis, and scoring.
"""

from __future__ import annotations

import re
from collections import Counter
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from contentforgeai.agents.base_agent import BaseAgent, AgentError
from contentforgeai.models.analytics import SEOReport
from contentforgeai.models.content import Content, ContentSection
from contentforgeai.models.task import Task, TaskType
from contentforgeai.utils.seo_scoring import SEOScorer
from contentforgeai.utils.text_analysis import TextAnalyzer
from contentforgeai.utils.readability import ReadabilityAnalyzer


class SEOAgent(BaseAgent):
    """Agent responsible for SEO optimization and analysis.

    This agent:
    - Analyzes keyword density and distribution
    - Evaluates heading structure (H1, H2, H3 hierarchy)
    - Checks meta tags (title, description)
    - Analyzes internal/external link structure
    - Scores readability
    - Provides actionable SEO recommendations
    """

    # SEO best practice thresholds
    THRESHOLDS = {
        "keyword_density_min": 0.5,
        "keyword_density_max": 3.0,
        "keyword_density_target": 2.0,
        "meta_title_min": 30,
        "meta_title_max": 60,
        "meta_desc_min": 120,
        "meta_desc_max": 160,
        "min_word_count": 300,
        "optimal_word_count": 1500,
        "max_heading_length": 70,
        "min_sections": 3,
        "ideal_paragraph_length": 150,
        "max_paragraph_length": 250,
        "min_images": 1,
        "ideal_images_per_300_words": 1,
    }

    def __init__(self, name: str = "SEOAgent", config: Optional[Dict] = None):
        super().__init__(name=name, config=config)
        self._text_analyzer = TextAnalyzer()
        self._readability_analyzer = ReadabilityAnalyzer()
        self._seo_scorer = SEOScorer()
        self._last_report: Optional[SEOReport] = None

    def _get_task_type(self) -> TaskType:
        return TaskType.SEO_OPTIMIZATION

    def _on_initialize(self) -> None:
        """Initialize SEO agent resources."""
        pass

    def validate_input(self, task: Task) -> List[str]:
        """Validate SEO task input."""
        errors = super().validate_input(task)
        if not task.input_data.get("content") and not task.input_data.get("body"):
            errors.append("Missing required field: 'content' or 'body'")
        return errors

    def _execute(self, task: Task) -> Task:
        """Execute the SEO optimization pipeline.

        Steps:
        1. Parse content
        2. Analyze keyword density and distribution
        3. Evaluate heading structure
        4. Check meta tags
        5. Analyze links
        6. Score readability
        7. Generate SEO report with recommendations
        """
        content_data = task.input_data.get("content", {})
        keywords = task.input_data.get("keywords", [])
        body = task.input_data.get("body", content_data.get("body", ""))

        self._logger.info(f"Starting SEO analysis for content with {len(keywords)} keywords")

        # Step 1: Keyword analysis
        self.update_progress(task, 15)
        keyword_analysis = self._analyze_keywords(body, keywords)

        # Step 2: Heading structure analysis
        self.update_progress(task, 30)
        heading_analysis = self._analyze_headings(body)

        # Step 3: Meta tag analysis
        self.update_progress(task, 45)
        meta_analysis = self._analyze_meta_tags(
            content_data.get("meta_title", ""),
            content_data.get("meta_description", ""),
            keywords,
        )

        # Step 4: Link analysis
        self.update_progress(task, 60)
        link_analysis = self._analyze_links(body)

        # Step 5: Readability analysis
        self.update_progress(task, 75)
        readability = self._readability_analyzer.analyze(body)

        # Step 6: Generate scores
        self.update_progress(task, 85)
        report = self._generate_report(
            body,
            keywords,
            keyword_analysis,
            heading_analysis,
            meta_analysis,
            link_analysis,
            readability,
            content_data,
        )

        # Step 7: Generate recommendations
        self.update_progress(task, 95)
        self._generate_recommendations(report)

        self._last_report = report
        task.output_data = {
            "seo_report": report.to_dict(),
            "keyword_analysis": keyword_analysis,
            "heading_analysis": heading_analysis,
            "meta_analysis": meta_analysis,
            "link_analysis": link_analysis,
            "readability": readability,
        }
        task.complete()

        self._logger.info(
            f"SEO analysis complete: score={report.overall_score:.1f}, "
            f"grade={report.grade}, issues={len(report.issues)}"
        )
        return task

    def _analyze_keywords(self, body: str, keywords: List[str]) -> Dict[str, Any]:
        """Analyze keyword usage in the content.

        Args:
            body: Content body text.
            keywords: Target keywords.

        Returns:
            Keyword analysis results.
        """
        if not body or not keywords:
            return {
                "density": {},
                "distribution": {},
                "in_headings": {},
                "in_first_paragraph": {},
                "total_words": len(body.split()) if body else 0,
            }

        body_lower = body.lower()
        words = body_lower.split()
        total_words = len(words)

        # Calculate keyword density
        density = {}
        for kw in keywords:
            kw_lower = kw.lower()
            count = body_lower.count(kw_lower)
            kw_words = len(kw_lower.split())
            # Density = (keyword occurrences * word count of keyword) / total words * 100
            density[kw] = round((count * kw_words / max(total_words, 1)) * 100, 2)

        # Analyze keyword distribution across sections
        sections = re.split(r'#{1,3}\s+', body)
        distribution = {}
        for kw in keywords:
            kw_lower = kw.lower()
            section_hits = sum(
                1 for s in sections if kw_lower in s.lower()
            )
            distribution[kw] = {
                "sections_with_keyword": section_hits,
                "total_sections": len(sections),
                "distribution_score": round(section_hits / max(len(sections), 1), 2),
            }

        # Check keywords in headings
        headings = re.findall(r'#{1,6}\s+(.+)', body)
        in_headings = {}
        for kw in keywords:
            kw_lower = kw.lower()
            matching = [h for h in headings if kw_lower in h.lower()]
            in_headings[kw] = len(matching)

        # Check keywords in first paragraph
        paragraphs = body.split("\n\n")
        first_para = paragraphs[0].lower() if paragraphs else ""
        in_first_para = {}
        for kw in keywords:
            in_first_para[kw] = kw.lower() in first_para

        return {
            "density": density,
            "distribution": distribution,
            "in_headings": in_headings,
            "in_first_paragraph": in_first_para,
            "total_words": total_words,
            "target_density": self.THRESHOLDS["keyword_density_target"],
        }

    def _analyze_headings(self, body: str) -> Dict[str, Any]:
        """Analyze heading structure of the content.

        Args:
            body: Content body in markdown.

        Returns:
            Heading analysis results.
        """
        headings = []
        for match in re.finditer(r'(#{1,6})\s+(.+)', body):
            level = len(match.group(1))
            text = match.group(2).strip()
            headings.append({
                "level": level,
                "text": text,
                "length": len(text),
            })

        # Count by level
        level_counts = Counter(h["level"] for h in headings)
        structure = {f"h{level}": count for level, count in sorted(level_counts.items())}

        # Check for issues
        issues = []
        if not headings:
            issues.append("No headings found in content")
        elif 1 not in level_counts:
            issues.append("Missing H1 heading")

        # Check for skipped levels
        levels_present = sorted(level_counts.keys())
        for i in range(len(levels_present) - 1):
            if levels_present[i + 1] - levels_present[i] > 1:
                issues.append(
                    f"Heading level skip: H{levels_present[i]} to H{levels_present[i + 1]}"
                )

        # Check heading lengths
        for h in headings:
            if h["length"] > self.THRESHOLDS["max_heading_length"]:
                issues.append(f"Heading too long ({h['length']} chars): '{h['text'][:50]}...'")

        return {
            "headings": headings,
            "structure": structure,
            "total_headings": len(headings),
            "issues": issues,
        }

    def _analyze_meta_tags(
        self,
        meta_title: str,
        meta_description: str,
        keywords: List[str],
    ) -> Dict[str, Any]:
        """Analyze meta tags.

        Args:
            meta_title: SEO meta title.
            meta_description: SEO meta description.
            keywords: Target keywords.

        Returns:
            Meta tag analysis results.
        """
        issues = []
        scores = {}

        # Meta title analysis
        title_length = len(meta_title)
        if not meta_title:
            issues.append("Missing meta title")
            scores["title"] = 0
        elif title_length < self.THRESHOLDS["meta_title_min"]:
            issues.append(f"Meta title too short ({title_length} chars, min {self.THRESHOLDS['meta_title_min']})")
            scores["title"] = 40
        elif title_length > self.THRESHOLDS["meta_title_max"]:
            issues.append(f"Meta title too long ({title_length} chars, max {self.THRESHOLDS['meta_title_max']})")
            scores["title"] = 60
        else:
            scores["title"] = 90

        # Check keywords in title
        if meta_title and keywords:
            title_lower = meta_title.lower()
            kw_in_title = sum(1 for kw in keywords if kw.lower() in title_lower)
            if kw_in_title == 0:
                issues.append("No target keywords in meta title")
                scores["title"] = max(scores.get("title", 0) - 20, 0)
            elif kw_in_title > 0:
                scores["title"] = min(scores.get("title", 0) + 10, 100)

        # Meta description analysis
        desc_length = len(meta_description)
        if not meta_description:
            issues.append("Missing meta description")
            scores["description"] = 0
        elif desc_length < self.THRESHOLDS["meta_desc_min"]:
            issues.append(f"Meta description too short ({desc_length} chars, min {self.THRESHOLDS['meta_desc_min']})")
            scores["description"] = 50
        elif desc_length > self.THRESHOLDS["meta_desc_max"]:
            issues.append(f"Meta description too long ({desc_length} chars, max {self.THRESHOLDS['meta_desc_max']})")
            scores["description"] = 70
        else:
            scores["description"] = 95

        # Check keywords in description
        if meta_description and keywords:
            desc_lower = meta_description.lower()
            kw_in_desc = sum(1 for kw in keywords if kw.lower() in desc_lower)
            if kw_in_desc == 0:
                issues.append("No target keywords in meta description")
                scores["description"] = max(scores.get("description", 0) - 15, 0)

        overall_score = sum(scores.values()) / max(len(scores), 1)

        return {
            "meta_title": meta_title,
            "meta_title_length": title_length,
            "meta_description": meta_description,
            "meta_description_length": desc_length,
            "scores": scores,
            "overall_score": round(overall_score, 1),
            "issues": issues,
        }

    def _analyze_links(self, body: str) -> Dict[str, Any]:
        """Analyze links in the content.

        Args:
            body: Content body text.

        Returns:
            Link analysis results.
        """
        # Find markdown links
        markdown_links = re.findall(r'\[([^\]]+)\]\(([^)]+)\)', body)

        # Find plain URLs
        plain_urls = re.findall(r'https?://[^\s\)]+', body)

        all_links = [(text, url) for text, url in markdown_links]
        all_links.extend([("", url) for url in plain_urls if url not in [l[1] for l in markdown_links]])

        internal_links = []
        external_links = []

        for text, url in all_links:
            # Simple heuristic: internal links don't start with http
            # In production, would compare domains
            if url.startswith(("http://", "https://")):
                external_links.append({"text": text, "url": url})
            else:
                internal_links.append({"text": text, "url": url})

        issues = []
        if not all_links:
            issues.append("No links found in content")
        if not external_links:
            issues.append("No external links found")
        if len(external_links) > 20:
            issues.append("Too many external links (may look spammy)")

        return {
            "total_links": len(all_links),
            "internal_links": len(internal_links),
            "external_links": len(external_links),
            "internal_link_details": internal_links,
            "external_link_details": external_links,
            "issues": issues,
        }

    def _generate_report(
        self,
        body: str,
        keywords: List[str],
        keyword_analysis: Dict[str, Any],
        heading_analysis: Dict[str, Any],
        meta_analysis: Dict[str, Any],
        link_analysis: Dict[str, Any],
        readability: Dict[str, Any],
        content_data: Dict[str, Any],
    ) -> SEOReport:
        """Generate comprehensive SEO report.

        Args:
            body: Content body.
            keywords: Target keywords.
            keyword_analysis: Keyword analysis results.
            heading_analysis: Heading analysis results.
            meta_analysis: Meta tag analysis results.
            link_analysis: Link analysis results.
            readability: Readability analysis results.
            content_data: Original content data.

        Returns:
            Comprehensive SEOReport.
        """
        total_words = len(body.split()) if body else 0

        # Calculate component scores
        keyword_score = self._seo_scorer.score_keywords(keyword_analysis, self.THRESHOLDS)
        readability_score = readability.get("score", 50)
        structure_score = self._seo_scorer.score_structure(heading_analysis, total_words, self.THRESHOLDS)
        meta_score = meta_analysis.get("overall_score", 0)
        link_score = self._seo_scorer.score_links(link_analysis)

        # Collect all issues
        all_issues = []
        all_issues.extend(heading_analysis.get("issues", []))
        all_issues.extend(meta_analysis.get("issues", []))
        all_issues.extend(link_analysis.get("issues", []))

        # Check word count
        if total_words < self.THRESHOLDS["min_word_count"]:
            all_issues.append(f"Content too short ({total_words} words, min {self.THRESHOLDS['min_word_count']})")

        report = SEOReport(
            content_id=content_data.get("id"),
            keyword_score=keyword_score,
            readability_score=readability_score,
            structure_score=structure_score,
            meta_score=meta_score,
            link_score=link_score,
            target_keywords=keywords,
            keyword_density=keyword_analysis.get("density", {}),
            word_count=total_words,
            reading_time_minutes=max(1, total_words // 250),
            readability_grade=readability.get("grade_level", "Unknown"),
            heading_structure=heading_analysis.get("structure", {}),
            meta_title=meta_analysis.get("meta_title"),
            meta_title_length=meta_analysis.get("meta_title_length", 0),
            meta_description=meta_analysis.get("meta_description"),
            meta_description_length=meta_analysis.get("meta_description_length", 0),
            internal_links=link_analysis.get("internal_links", 0),
            external_links=link_analysis.get("external_links", 0),
            issues=all_issues,
        )

        report.calculate_overall_score()
        return report

    def _generate_recommendations(self, report: SEOReport) -> None:
        """Generate SEO improvement recommendations.

        Args:
            report: SEO report to add recommendations to.
        """
        recommendations = []

        # Keyword recommendations
        if report.keyword_score < 50:
            recommendations.append(
                "Improve keyword usage: Ensure target keywords appear in the first paragraph, "
                "headings, and throughout the content with 1-3% density."
            )

        if report.keyword_score < 70:
            for kw, density in report.keyword_density.items():
                if density < self.THRESHOLDS["keyword_density_min"]:
                    recommendations.append(
                        f"Keyword '{kw}' has low density ({density}%). "
                        f"Consider adding more instances naturally."
                    )
                elif density > self.THRESHOLDS["keyword_density_max"]:
                    recommendations.append(
                        f"Keyword '{kw}' has high density ({density}%). "
                        f"Consider reducing to avoid keyword stuffing."
                    )

        # Readability recommendations
        if report.readability_score < 50:
            recommendations.append(
                "Improve readability: Use shorter sentences, simpler words, "
                "and break up long paragraphs."
            )

        # Structure recommendations
        if report.structure_score < 50:
            recommendations.append(
                "Improve content structure: Add more headings, use proper H1-H3 hierarchy, "
                "and organize content into clear sections."
            )

        # Meta tag recommendations
        if not report.meta_title:
            recommendations.append("Add a meta title (30-60 characters, include primary keyword)")
        if not report.meta_description:
            recommendations.append("Add a meta description (120-160 characters, include call to action)")

        # Link recommendations
        if report.internal_links == 0:
            recommendations.append("Add internal links to related content")
        if report.external_links == 0:
            recommendations.append("Add external links to authoritative sources")

        # Word count recommendations
        if report.word_count < self.THRESHOLDS["min_word_count"]:
            recommendations.append(
                f"Increase word count (currently {report.word_count}, "
                f"aim for {self.THRESHOLDS['optimal_word_count']}+ words)"
            )

        report.suggestions = recommendations

    @property
    def last_report(self) -> Optional[SEOReport]:
        """Get the last generated SEO report."""
        return self._last_report
