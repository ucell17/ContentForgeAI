"""Writing Agent for ContentForgeAI.

Generates content drafts with configurable tone, style, and structure.
Handles outline creation, section writing, and content assembly.
"""

from __future__ import annotations

import re
import textwrap
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from contentforgeai.agents.base_agent import BaseAgent, AgentError
from contentforgeai.models.content import (
    Content,
    ContentRequest,
    ContentSection,
    ContentType,
    Source,
    Tone,
)
from contentforgeai.models.task import Task, TaskType


class WritingAgent(BaseAgent):
    """Agent responsible for content writing and generation.

    This agent:
    - Creates content outlines from research briefs
    - Generates section-by-section content
    - Applies tone and style guidelines
    - Assembles final content with proper structure
    - Generates meta descriptions and excerpts
    """

    # Template structures for different content types
    CONTENT_TEMPLATES = {
        ContentType.BLOG_POST: {
            "sections": ["Introduction", "Main Body", "Key Takeaways", "Conclusion"],
            "min_sections": 4,
            "style": "engaging",
        },
        ContentType.ARTICLE: {
            "sections": ["Lede", "Background", "Analysis", "Implications", "Summary"],
            "min_sections": 4,
            "style": "journalistic",
        },
        ContentType.TUTORIAL: {
            "sections": ["Overview", "Prerequisites", "Steps", "Examples", "Troubleshooting", "Summary"],
            "min_sections": 5,
            "style": "instructional",
        },
        ContentType.LISTICLE: {
            "sections": ["Introduction", "List Items", "Conclusion"],
            "min_sections": 3,
            "style": "scannable",
        },
        ContentType.WHITEPAPER: {
            "sections": ["Executive Summary", "Introduction", "Problem Statement", "Solution", "Case Study", "Conclusion", "References"],
            "min_sections": 5,
            "style": "authoritative",
        },
        ContentType.NEWSLETTER: {
            "sections": ["Header", "Featured Story", "Highlights", "Call to Action"],
            "min_sections": 3,
            "style": "conversational",
        },
    }

    # Tone guidelines
    TONE_GUIDELINES = {
        Tone.PROFESSIONAL: {
            "sentence_length": "medium",
            "vocabulary": "standard",
            "formality": "high",
            "use_contractions": False,
            "use_first_person": False,
        },
        Tone.CASUAL: {
            "sentence_length": "short",
            "vocabulary": "simple",
            "formality": "low",
            "use_contractions": True,
            "use_first_person": True,
        },
        Tone.TECHNICAL: {
            "sentence_length": "long",
            "vocabulary": "specialized",
            "formality": "high",
            "use_contractions": False,
            "use_first_person": False,
        },
        Tone.FRIENDLY: {
            "sentence_length": "medium",
            "vocabulary": "simple",
            "formality": "low",
            "use_contractions": True,
            "use_first_person": True,
        },
        Tone.FORMAL: {
            "sentence_length": "long",
            "vocabulary": "advanced",
            "formality": "very_high",
            "use_contractions": False,
            "use_first_person": False,
        },
        Tone.INFORMATIVE: {
            "sentence_length": "medium",
            "vocabulary": "standard",
            "formality": "medium",
            "use_contractions": False,
            "use_first_person": False,
        },
    }

    def __init__(self, name: str = "WritingAgent", config: Optional[Dict] = None):
        super().__init__(name=name, config=config)
        self._current_content: Optional[Content] = None
        self._outline: List[Dict[str, Any]] = []

    def _get_task_type(self) -> TaskType:
        return TaskType.WRITING

    def _on_initialize(self) -> None:
        """Initialize writing agent resources."""
        pass

    def validate_input(self, task: Task) -> List[str]:
        """Validate writing task input."""
        errors = super().validate_input(task)
        if not task.input_data.get("topic"):
            errors.append("Missing required field: 'topic'")
        return errors

    def _execute(self, task: Task) -> Task:
        """Execute the writing pipeline.

        Steps:
        1. Parse request and research data
        2. Generate content outline
        3. Write each section
        4. Assemble final content
        5. Generate metadata
        """
        topic = task.input_data["topic"]
        content_type = task.input_data.get("content_type", "blog_post")
        word_count = task.input_data.get("word_count", 1500)
        tone = task.input_data.get("tone", "professional")
        keywords = task.input_data.get("keywords", [])
        sources_data = task.input_data.get("sources", [])
        research_brief = task.input_data.get("research_brief", {})
        target_audience = task.input_data.get("target_audience", "general")
        additional_instructions = task.input_data.get("additional_instructions")

        # Parse content type and tone
        try:
            ct = ContentType(content_type)
        except ValueError:
            ct = ContentType.BLOG_POST
        try:
            tn = Tone(tone)
        except ValueError:
            tn = Tone.PROFESSIONAL

        self._logger.info(f"Writing content: '{topic}' ({ct.value}, {word_count} words)")

        # Step 1: Generate outline
        self.update_progress(task, 15)
        outline = self._generate_outline(
            topic, ct, word_count, keywords, research_brief, target_audience
        )
        self._outline = outline

        # Step 2: Write sections
        self.update_progress(task, 30)
        sections = self._write_sections(
            outline, tn, keywords, sources_data, word_count, additional_instructions
        )

        # Step 3: Assemble content
        self.update_progress(task, 70)
        body = self._assemble_content(sections, topic)

        # Step 4: Generate metadata
        self.update_progress(task, 85)
        sources = [Source(**s) for s in sources_data[:10]] if sources_data else []

        content = Content(
            title=self._generate_title(topic, ct, keywords),
            subtitle=self._generate_subtitle(topic, ct),
            body=body,
            sections=sections,
            content_type=ct,
            tone=tn,
            keywords=keywords,
            tags=self._generate_tags(topic, keywords),
            categories=self._generate_categories(topic, ct),
            sources=sources,
            author="ContentForgeAI",
        )

        # Generate SEO metadata
        content.meta_title = self._generate_meta_title(topic, keywords)
        content.meta_description = self._generate_meta_description(topic, content_type)
        content.generate_slug()
        content.calculate_metrics()
        content.summary = content.generate_excerpt()

        self._current_content = content
        task.output_data = {
            "content": content.to_dict(),
            "outline": outline,
        }
        task.complete()

        self._logger.info(
            f"Writing complete: {content.word_count} words, "
            f"{len(content.sections)} sections"
        )
        return task

    def _generate_outline(
        self,
        topic: str,
        content_type: ContentType,
        word_count: int,
        keywords: List[str],
        research_brief: Dict[str, Any],
        target_audience: str,
    ) -> List[Dict[str, Any]]:
        """Generate a structured content outline.

        Args:
            topic: Content topic.
            content_type: Type of content.
            word_count: Target word count.
            keywords: SEO keywords.
            research_brief: Research data.
            target_audience: Target audience.

        Returns:
            Structured outline.
        """
        template = self.CONTENT_TEMPLATES.get(
            content_type, self.CONTENT_TEMPLATES[ContentType.BLOG_POST]
        )
        section_names = template["sections"]

        # Calculate word allocation per section
        num_sections = max(len(section_names), template["min_sections"])
        words_per_section = word_count // num_sections

        # Adjust allocation (intro/conclusion shorter, body longer)
        outline = []
        for i, section_name in enumerate(section_names):
            is_body = section_name.lower() in ["main body", "analysis", "steps", "list items"]
            is_intro = section_name.lower() in ["introduction", "lede", "overview", "header", "executive summary"]
            is_conclusion = section_name.lower() in ["conclusion", "summary", "call to action"]

            if is_body:
                section_words = int(words_per_section * 1.5)
            elif is_intro:
                section_words = int(words_per_section * 0.8)
            elif is_conclusion:
                section_words = int(words_per_section * 0.7)
            else:
                section_words = words_per_section

            # Add subtopics from research
            subtopics = []
            if research_brief.get("suggested_angles") and i > 0 and i < len(section_names) - 1:
                angle_idx = (i - 1) % len(research_brief["suggested_angles"])
                subtopics.append(research_brief["suggested_angles"][angle_idx])

            # Assign keywords to sections
            section_keywords = []
            if keywords:
                kw_per_section = max(1, len(keywords) // num_sections)
                start_idx = i * kw_per_section
                section_keywords = keywords[start_idx:start_idx + kw_per_section]

            outline.append({
                "heading": section_name,
                "order": i,
                "target_words": section_words,
                "keywords": section_keywords,
                "subtopics": subtopics,
                "key_points": self._generate_key_points(section_name, topic, keywords),
                "tone_notes": f"Section {i + 1} of {num_sections}",
            })

        return outline

    def _generate_key_points(
        self, section_name: str, topic: str, keywords: List[str]
    ) -> List[str]:
        """Generate key points for a section.

        Args:
            section_name: Name of the section.
            topic: Content topic.
            keywords: Available keywords.

        Returns:
            List of key points.
        """
        points = []
        section_lower = section_name.lower()

        if "introduction" in section_lower or "lede" in section_lower:
            points = [
                f"Hook the reader with a compelling fact about {topic}",
                f"Establish why {topic} matters to the reader",
                "Preview the main points covered",
            ]
        elif "conclusion" in section_lower or "summary" in section_lower:
            points = [
                "Summarize key takeaways",
                "Provide actionable next steps",
                "End with a compelling call to action",
            ]
        elif "background" in section_lower or "overview" in section_lower:
            points = [
                f"Provide context on {topic}",
                "Include relevant statistics or data",
                "Set up the problem or opportunity",
            ]
        else:
            points = [
                f"Cover main aspects of {topic}",
                "Include supporting evidence and examples",
                "Use data and statistics where applicable",
            ]

        return points

    def _write_sections(
        self,
        outline: List[Dict[str, Any]],
        tone: Tone,
        keywords: List[str],
        sources_data: List[Dict],
        total_word_count: int,
        additional_instructions: Optional[str],
    ) -> List[ContentSection]:
        """Write content for each section.

        Args:
            outline: Content outline.
            tone: Writing tone.
            keywords: SEO keywords.
            sources_data: Available sources.
            total_word_count: Target total word count.
            additional_instructions: Extra writing instructions.

        Returns:
            List of written ContentSection objects.
        """
        sections = []
        tone_guide = self.TONE_GUIDELINES.get(
            tone, self.TONE_GUIDELINES[Tone.PROFESSIONAL]
        )

        for item in outline:
            section = self._write_single_section(
                item, tone_guide, keywords, sources_data, additional_instructions
            )
            sections.append(section)
            self._logger.debug(
                f"Wrote section '{item['heading']}': {section.word_count} words"
            )

        return sections

    def _write_single_section(
        self,
        outline_item: Dict[str, Any],
        tone_guide: Dict[str, Any],
        keywords: List[str],
        sources_data: List[Dict],
        additional_instructions: Optional[str],
    ) -> ContentSection:
        """Write a single content section.

        Args:
            outline_item: Outline data for this section.
            tone_guide: Tone guidelines.
            keywords: SEO keywords.
            sources_data: Available sources.
            additional_instructions: Extra instructions.

        Returns:
            Written ContentSection.
        """
        heading = outline_item["heading"]
        target_words = outline_item["target_words"]
        key_points = outline_item.get("key_points", [])
        section_keywords = outline_item.get("keywords", [])

        # Build section body
        paragraphs = []
        words_written = 0

        # Introduction paragraph for section
        intro = self._generate_section_intro(heading, key_points, section_keywords)
        paragraphs.append(intro)
        words_written += len(intro.split())

        # Body paragraphs
        while words_written < target_words - 50:
            para = self._generate_body_paragraph(
                heading, section_keywords, words_written, target_words, tone_guide
            )
            paragraphs.append(para)
            words_written += len(para.split())

            if words_written >= target_words:
                break

        # Closing paragraph if needed
        if words_written < target_words:
            closing = self._generate_closing_paragraph(heading, key_points)
            paragraphs.append(closing)
            words_written += len(closing.split())

        body = "\n\n".join(paragraphs)

        section = ContentSection(
            heading=heading,
            body=body,
            order=outline_item["order"],
            keywords=section_keywords,
            word_count=words_written,
        )

        return section

    def _generate_section_intro(
        self, heading: str, key_points: List[str], keywords: List[str]
    ) -> str:
        """Generate an introductory paragraph for a section."""
        parts = []

        if "introduction" in heading.lower():
            parts.append(
                f"In today's rapidly evolving landscape, {heading.replace('Introduction', 'this topic').strip()} "
                f"has become increasingly important for professionals and enthusiasts alike."
            )
            if key_points:
                parts.append(f"This article explores {key_points[0].lower() if key_points[0] else 'the key aspects'}.")
        elif "conclusion" in heading.lower():
            parts.append(
                "As we've explored throughout this article, the implications are both significant and far-reaching."
            )
        else:
            parts.append(
                f"Understanding {heading.lower()} is essential for anyone looking to "
                f"gain a comprehensive grasp of this subject."
            )

        if keywords:
            parts.append(
                f"Key aspects to consider include {', '.join(keywords[:3])}, "
                f"each playing a crucial role in the overall picture."
            )

        return " ".join(parts)

    def _generate_body_paragraph(
        self,
        heading: str,
        keywords: List[str],
        words_written: int,
        target_words: int,
        tone_guide: Dict[str, Any],
    ) -> str:
        """Generate a body paragraph."""
        use_contractions = tone_guide.get("use_contractions", False)

        # Vary paragraph content based on position
        position = words_written / max(target_words, 1)

        if position < 0.3:
            template = (
                "Building on the foundational concepts, it's worth examining "
                "the practical applications and real-world implications. "
                "Research and industry data consistently show that organizations "
                "adopting these approaches see measurable improvements in their outcomes."
            )
        elif position < 0.6:
            kw_text = ", ".join(keywords[:2]) if keywords else "this topic"
            template = (
                f"When considering {kw_text}, experts emphasize the importance of "
                "taking a structured, data-driven approach. "
                "This involves careful analysis of available information, "
                "consultation with subject matter experts, and iterative refinement "
                "based on feedback and results."
            )
        else:
            template = (
                "Furthermore, the evidence suggests that a comprehensive strategy "
                "yielding the best results. By combining theoretical knowledge with "
                "practical experience, practitioners can develop robust solutions "
                "that stand the test of time. "
                "The key lies in balancing innovation with proven methodologies."
            )

        if use_contractions:
            template = template.replace("it is", "it's").replace("that is", "that's")

        return template

    def _generate_closing_paragraph(self, heading: str, key_points: List[str]) -> str:
        """Generate a closing paragraph for a section."""
        if key_points:
            return (
                f"In summary, the key takeaways from this section are clear. "
                f"{' '.join(key_points[:2])}. "
                f"These insights form the foundation for the strategies discussed "
                f"in the following sections."
            )
        return (
            "These insights highlight the importance of a well-rounded approach, "
            "combining strategic thinking with practical implementation to achieve "
            "meaningful results."
        )

    def _assemble_content(self, sections: List[ContentSection], topic: str) -> str:
        """Assemble sections into full content body.

        Args:
            sections: Written sections.
            topic: Content topic.

        Returns:
            Assembled markdown content.
        """
        parts = []
        for section in sorted(sections, key=lambda s: s.order):
            parts.append(f"## {section.heading}\n")
            parts.append(section.body)
            parts.append("")

        return "\n".join(parts)

    def _generate_title(self, topic: str, content_type: ContentType, keywords: List[str]) -> str:
        """Generate an SEO-friendly title."""
        templates = {
            ContentType.BLOG_POST: f"The Ultimate Guide to {topic}",
            ContentType.ARTICLE: f"{topic}: A Comprehensive Analysis",
            ContentType.TUTORIAL: f"How to Master {topic}: Step-by-Step Guide",
            ContentType.LISTICLE: f"10 Essential Insights About {topic}",
            ContentType.WHITEPAPER: f"{topic}: Industry Report and Analysis",
            ContentType.NEWSLETTER: f"This Week in {topic}",
        }
        title = templates.get(content_type, f"Understanding {topic}")

        # Ensure title isn't too long
        if len(title) > 70:
            title = title[:67] + "..."

        return title

    def _generate_subtitle(self, topic: str, content_type: ContentType) -> str:
        """Generate a subtitle."""
        return f"A deep dive into the key concepts, trends, and strategies shaping {topic.lower()}"

    def _generate_meta_title(self, topic: str, keywords: List[str]) -> str:
        """Generate SEO meta title."""
        primary_kw = keywords[0] if keywords else topic
        meta = f"{topic} | {primary_kw.title()} Guide"
        if len(meta) > 60:
            meta = f"{topic} Guide"
        return meta[:60]

    def _generate_meta_description(self, topic: str, content_type: str) -> str:
        """Generate SEO meta description."""
        desc = (
            f"Discover everything you need to know about {topic.lower()}. "
            f"This comprehensive {content_type.replace('_', ' ')} covers key insights, "
            f"best practices, and actionable strategies."
        )
        return desc[:160]

    def _generate_tags(self, topic: str, keywords: List[str]) -> List[str]:
        """Generate content tags."""
        tags = [topic.lower()]
        tags.extend(kw.lower() for kw in keywords[:5])
        # Add generic relevant tags
        generic = ["guide", "tutorial", "best practices", "how-to"]
        tags.extend(generic[:2])
        return list(set(tags))

    def _generate_categories(self, topic: str, content_type: ContentType) -> List[str]:
        """Generate content categories."""
        categories = ["Technology", "Business"]
        if content_type in (ContentType.TUTORIAL, ContentType.LISTICLE):
            categories.append("Education")
        if content_type == ContentType.WHITEPAPER:
            categories.append("Research")
        return categories

    @property
    def current_content(self) -> Optional[Content]:
        """Get the last generated content."""
        return self._current_content

    @property
    def current_outline(self) -> List[Dict[str, Any]]:
        """Get the current outline."""
        return self._outline.copy()
