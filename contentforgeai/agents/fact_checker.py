"""Fact Checker Agent for ContentForgeAI.

Extracts and verifies factual claims, statistics, quotes, and
assertions in content to ensure accuracy and credibility.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from contentforgeai.agents.base_agent import BaseAgent, AgentError
from contentforgeai.models.content import Claim, FactCheckResult
from contentforgeai.models.task import Task, TaskType


class FactChecker(BaseAgent):
    """Agent responsible for fact-checking and claim verification.

    This agent:
    - Extracts factual claims from content
    - Identifies statistics, dates, quotes, and assertions
    - Verifies claims against available sources
    - Scores confidence levels for each claim
    - Flags potentially inaccurate content
    - Provides improvement suggestions
    """

    # Patterns that indicate factual claims
    CLAIM_PATTERNS = {
        "statistic": [
            r'\d+\.?\d*\s*%',                            # percentages
            r'\$\d[\d,]*\.?\d*',                          # dollar amounts
            r'\d[\d,]*\.?\d*\s*(?:million|billion|trillion)',  # large numbers
            r'(?:increased|decreased|grew|fell|rose|dropped)\s+by\s+\d+',  # changes
            r'(?:average|median|mean)\s+(?:of|is|was)\s+\d+',  # averages
        ],
        "date_reference": [
            r'(?:in|since|during|from)\s+\d{4}',         # year references
            r'(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}',  # full dates
            r'\d{1,2}/\d{1,2}/\d{2,4}',                  # date formats
        ],
        "quote": [
            r'"[^"]{20,}"',                               # double-quoted text
            r'(?:said|stated|according to|mentioned)\s+(?:that\s+)?[A-Z]',  # attributions
            r'(?:as\s+)?[A-Z][a-z]+\s+(?:said|stated|noted|explained|added)',  # source quotes
        ],
        "assertion": [
            r'(?:is|are|was|were)\s+(?:the\s+)?(?:most|least|best|worst|first|last|only|largest|smallest)',  # superlatives
            r'(?:always|never|every|all|none|no\s+one)\s+\w+',  # absolutes
            r'(?:research|studies|evidence)\s+(?:shows|suggests|indicates|proves)',  # research claims
            r'(?:according to|based on|as reported by)',  # source attributions
        ],
    }

    # Confidence scoring weights
    CONFIDENCE_WEIGHTS = {
        "has_source": 0.30,
        "has_specific_data": 0.25,
        "is_verifiable": 0.20,
        "matches_source": 0.25,
    }

    def __init__(self, name: str = "FactChecker", config: Optional[Dict] = None):
        super().__init__(name=name, config=config)
        self._confidence_threshold: float = 0.7
        self._require_citations: bool = True
        self._last_result: Optional[FactCheckResult] = None

    def _get_task_type(self) -> TaskType:
        return TaskType.FACT_CHECKING

    def _on_initialize(self) -> None:
        """Initialize fact checker resources."""
        self._confidence_threshold = self._config.get("confidence_threshold", 0.7)
        self._require_citations = self._config.get("require_citations", True)

    def validate_input(self, task: Task) -> List[str]:
        """Validate fact-check task input."""
        errors = super().validate_input(task)
        if not task.input_data.get("content") and not task.input_data.get("body"):
            errors.append("Missing required field: 'content' or 'body'")
        return errors

    def _execute(self, task: Task) -> Task:
        """Execute the fact-checking pipeline.

        Steps:
        1. Extract claims from content
        2. Categorize claims
        3. Verify claims against sources
        4. Score confidence levels
        5. Generate fact-check report
        """
        content_data = task.input_data.get("content", {})
        body = task.input_data.get("body", content_data.get("body", ""))
        sources_data = task.input_data.get("sources", [])
        topic = task.input_data.get("topic", content_data.get("title", "content"))

        self._logger.info(f"Starting fact-check for: '{topic}'")

        # Step 1: Extract claims
        self.update_progress(task, 15)
        claims = self._extract_claims(body)

        # Step 2: Categorize claims
        self.update_progress(task, 30)
        categorized = self._categorize_claims(claims)

        # Step 3: Verify against sources
        self.update_progress(task, 50)
        verified_claims = self._verify_claims(categorized, sources_data)

        # Step 4: Score confidence
        self.update_progress(task, 70)
        scored_claims = self._score_confidence(verified_claims, sources_data)

        # Step 5: Generate report
        self.update_progress(task, 85)
        result = self._generate_report(scored_claims, sources_data)

        self._last_result = result
        task.output_data = {
            "fact_check_result": result.to_dict(),
            "claims_extracted": len(claims),
            "claims_verified": result.verified_count,
            "overall_accuracy": result.overall_accuracy,
            "passed": result.passed,
        }
        task.complete()

        self._logger.info(
            f"Fact-check complete: {result.total_claims} claims, "
            f"{result.verified_count} verified, accuracy: {result.overall_accuracy:.1%}"
        )
        return task

    def _extract_claims(self, body: str) -> List[Dict[str, Any]]:
        """Extract factual claims from content.

        Args:
            body: Content body text.

        Returns:
            List of extracted claim dictionaries.
        """
        claims = []
        seen_texts = set()

        for category, patterns in self.CLAIM_PATTERNS.items():
            for pattern in patterns:
                for match in re.finditer(pattern, body, re.IGNORECASE):
                    text = match.group(0).strip()
                    # Deduplicate
                    normalized = text.lower().strip()
                    if normalized in seen_texts or len(text) < 10:
                        continue
                    seen_texts.add(normalized)

                    # Find the sentence containing this claim
                    start = max(0, match.start() - 100)
                    end = min(len(body), match.end() + 100)
                    context = body[start:end]
                    sentence = self._extract_sentence(body, match.start(), match.end())

                    claims.append({
                        "text": text,
                        "sentence": sentence,
                        "category": category,
                        "position": match.start(),
                        "context": context,
                    })

        return claims

    def _extract_sentence(self, body: str, start: int, end: int) -> str:
        """Extract the full sentence containing the match.

        Args:
            body: Full text.
            start: Match start position.
            end: Match end position.

        Returns:
            The sentence containing the match.
        """
        # Find sentence boundaries
        sentence_start = start
        while sentence_start > 0 and body[sentence_start - 1] not in '.!?\n':
            sentence_start -= 1

        sentence_end = end
        while sentence_end < len(body) and body[sentence_end] not in '.!?\n':
            sentence_end += 1

        return body[sentence_start:sentence_end].strip()

    def _categorize_claims(
        self, claims: List[Dict[str, Any]]
    ) -> List[Claim]:
        """Categorize extracted claims into Claim objects.

        Args:
            claims: Raw extracted claims.

        Returns:
            List of categorized Claim objects.
        """
        categorized = []
        for claim_data in claims:
            category = claim_data.get("category", "assertion")

            # Determine if citation is needed
            needs_citation = category in ("statistic", "quote", "assertion")

            claim = Claim(
                text=claim_data.get("sentence", claim_data.get("text", "")),
                category=category,
                needs_citation=needs_citation,
            )
            categorized.append(claim)

        return categorized

    def _verify_claims(
        self, claims: List[Claim], sources_data: List[Dict]
    ) -> List[Claim]:
        """Verify claims against available sources.

        Args:
            claims: Claims to verify.
            sources_data: Available sources.

        Returns:
            Claims with verification results.
        """
        # Build source text corpus
        source_texts = []
        for source in sources_data:
            text = source.get("excerpt", "") or source.get("raw_content", "")
            if text:
                source_texts.append({
                    "text": text.lower(),
                    "url": source.get("url", ""),
                    "title": source.get("title", ""),
                })

        for claim in claims:
            claim_lower = claim.text.lower()

            # Check each source for supporting evidence
            best_match = None
            best_score = 0.0

            for source in source_texts:
                score = self._calculate_text_overlap(claim_lower, source["text"])
                if score > best_score:
                    best_score = score
                    best_match = source

            if best_match and best_score > 0.3:
                claim.source_url = best_match["url"]
                claim.verification_source = best_match["title"]
                claim.is_verified = best_score > 0.5
                claim.confidence = min(best_score, 1.0)
            else:
                claim.is_verified = False
                claim.confidence = max(best_score, 0.0)

        return claims

    def _calculate_text_overlap(self, text1: str, text2: str) -> float:
        """Calculate text overlap score between two strings.

        Args:
            text1: First text.
            text2: Second text.

        Returns:
            Overlap score between 0 and 1.
        """
        words1 = set(re.findall(r'\b\w{3,}\b', text1.lower()))
        words2 = set(re.findall(r'\b\w{3,}\b', text2.lower()))

        if not words1 or not words2:
            return 0.0

        intersection = words1 & words2
        union = words1 | words2

        # Jaccard similarity
        jaccard = len(intersection) / len(union) if union else 0.0

        # Boost for number matches
        numbers1 = set(re.findall(r'\d+\.?\d*', text1))
        numbers2 = set(re.findall(r'\d+\.?\d*', text2))
        number_match = len(numbers1 & numbers2) / max(len(numbers1 | numbers2), 1)

        return jaccard * 0.6 + number_match * 0.4

    def _score_confidence(
        self, claims: List[Claim], sources_data: List[Dict]
    ) -> List[Claim]:
        """Score confidence for each claim.

        Args:
            claims: Verified claims.
            sources_data: Available sources.

        Returns:
            Claims with confidence scores.
        """
        has_sources = len(sources_data) > 0

        for claim in claims:
            scores = {}

            # Has source reference
            scores["has_source"] = 1.0 if claim.source_url else 0.0

            # Has specific data (numbers, dates)
            has_numbers = bool(re.search(r'\d', claim.text))
            scores["has_specific_data"] = 1.0 if has_numbers else 0.3

            # Is verifiable type
            verifiable_types = ("statistic", "date_reference")
            scores["is_verifiable"] = (
                1.0 if claim.category in verifiable_types else 0.5
            )

            # Matches source content
            scores["matches_source"] = claim.confidence

            # Weighted confidence
            total = sum(
                scores.get(k, 0) * v
                for k, v in self.CONFIDENCE_WEIGHTS.items()
            )
            claim.confidence = round(min(total, 1.0), 3)

            # Update verification status based on confidence
            if claim.confidence >= self._confidence_threshold:
                claim.is_verified = True

        return claims

    def _generate_report(
        self, claims: List[Claim], sources_data: List[Dict]
    ) -> FactCheckResult:
        """Generate comprehensive fact-check report.

        Args:
            claims: All scored claims.
            sources_data: Available sources.

        Returns:
            FactCheckResult with all findings.
        """
        result = FactCheckResult(claims=claims)
        result.calculate_stats()

        # Generate issues
        issues = []
        suggestions = []

        for claim in claims:
            if not claim.is_verified and claim.needs_citation:
                if claim.category == "statistic":
                    issues.append(
                        f"Unverified statistic: '{claim.text[:80]}...' "
                        f"needs a credible source"
                    )
                    suggestions.append(
                        "Add source citations for all statistics and data points"
                    )
                elif claim.category == "quote":
                    issues.append(
                        f"Unverified quote: '{claim.text[:80]}...' "
                        f"needs attribution"
                    )
                    suggestions.append(
                        "Verify quotes with original source and add proper attribution"
                    )
                elif claim.category == "assertion":
                    issues.append(
                        f"Unverified assertion: '{claim.text[:80]}...'"
                    )

            # Check for absolute language
            absolutes = ["always", "never", "every", "all", "none", "no one"]
            if any(word in claim.text.lower() for word in absolutes):
                suggestions.append(
                    "Consider qualifying absolute statements "
                    "(e.g., 'almost always' instead of 'always')"
                )

        # Deduplicate suggestions
        unique_suggestions = list(dict.fromkeys(suggestions))[:10]

        # Check if we have enough sources
        if len(sources_data) < 3:
            issues.append("Limited source material for verification")
            suggestions.append("Increase the number of research sources")

        result.issues = issues
        result.suggestions = unique_suggestions
        result.passed = result.overall_accuracy >= self._confidence_threshold

        return result

    @property
    def last_result(self) -> Optional[FactCheckResult]:
        """Get the last fact-check result."""
        return self._last_result

    def get_claim_summary(self) -> Dict[str, int]:
        """Get a summary of claim categories."""
        if not self._last_result:
            return {}
        summary: Dict[str, int] = {}
        for claim in self._last_result.claims:
            cat = claim.category or "unknown"
            summary[cat] = summary.get(cat, 0) + 1
        return summary
