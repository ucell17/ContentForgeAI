"""Visual Planner Agent for ContentForgeAI.

Plans image placement, generates alt text, suggests visual content
types, and creates a comprehensive visual strategy for content.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from contentforgeai.agents.base_agent import BaseAgent, AgentError
from contentforgeai.models.content import ContentSection, VisualAsset, VisualPlan
from contentforgeai.models.task import Task, TaskType


class VisualPlanner(BaseAgent):
    """Agent responsible for visual content planning.

    This agent:
    - Analyzes content structure for visual placement opportunities
    - Plans image types and positions throughout content
    - Generates descriptive alt text for accessibility
    - Suggests infographics, charts, and diagrams
    - Estimates visual content costs
    - Ensures visual variety and engagement
    """

    # Visual asset types and their characteristics
    ASSET_TYPES = {
        "hero_image": {
            "description": "Main header/hero image for the content",
            "typical_dimensions": "1200x630",
            "avg_cost": 25.0,
            "priority": "high",
        },
        "section_image": {
            "description": "Image to break up text and illustrate a section",
            "typical_dimensions": "800x450",
            "avg_cost": 15.0,
            "priority": "medium",
        },
        "infographic": {
            "description": "Data visualization or process diagram",
            "typical_dimensions": "800x2000",
            "avg_cost": 100.0,
            "priority": "medium",
        },
        "chart": {
            "description": "Chart or graph showing data or statistics",
            "typical_dimensions": "600x400",
            "avg_cost": 30.0,
            "priority": "medium",
        },
        "icon": {
            "description": "Small icon for lists or feature highlights",
            "typical_dimensions": "64x64",
            "avg_cost": 5.0,
            "priority": "low",
        },
        "screenshot": {
            "description": "Screenshot showing a tool or interface",
            "typical_dimensions": "1024x768",
            "avg_cost": 0.0,
            "priority": "low",
        },
        "quote_image": {
            "description": "Styled quote or key takeaway visual",
            "typical_dimensions": "1080x1080",
            "avg_cost": 10.0,
            "priority": "low",
        },
        "comparison_table": {
            "description": "Visual comparison table or matrix",
            "typical_dimensions": "800x600",
            "avg_cost": 40.0,
            "priority": "medium",
        },
    }

    # Alt text templates
    ALT_TEXT_TEMPLATES = [
        "Illustration showing {topic} concept of {detail}",
        "Diagram depicting {detail} in {topic}",
        "Visual representation of {detail} for {topic}",
        "Image illustrating {detail} related to {topic}",
        "{topic}: {detail} overview",
    ]

    def __init__(self, name: str = "VisualPlanner", config: Optional[Dict] = None):
        super().__init__(name=name, config=config)
        self._last_plan: Optional[VisualPlan] = None
        self._min_images: int = 3
        self._max_images: int = 8

    def _get_task_type(self) -> TaskType:
        return TaskType.VISUAL_PLANNING

    def _on_initialize(self) -> None:
        """Initialize visual planner resources."""
        self._min_images = self._config.get("min_images", 3)
        self._max_images = self._config.get("max_images", 8)

    def validate_input(self, task: Task) -> List[str]:
        """Validate visual planning task input."""
        errors = super().validate_input(task)
        if not task.input_data.get("content") and not task.input_data.get("sections"):
            errors.append("Missing required field: 'content' or 'sections'")
        return errors

    def _execute(self, task: Task) -> Task:
        """Execute the visual planning pipeline.

        Steps:
        1. Analyze content structure
        2. Identify visual placement opportunities
        3. Determine optimal asset types
        4. Generate alt text
        5. Create visual plan
        """
        content_data = task.input_data.get("content", {})
        sections_data = task.input_data.get("sections", [])
        topic = task.input_data.get("topic", content_data.get("title", "content"))
        word_count = task.input_data.get(
            "word_count", content_data.get("word_count", 1500)
        )
        content_type = task.input_data.get("content_type", "blog_post")

        self._logger.info(f"Planning visuals for: '{topic}'")

        # Step 1: Analyze content structure
        self.update_progress(task, 15)
        sections = self._parse_sections(sections_data, content_data)

        # Step 2: Identify placement opportunities
        self.update_progress(task, 30)
        opportunities = self._identify_opportunities(sections, word_count)

        # Step 3: Plan assets
        self.update_progress(task, 50)
        assets = self._plan_assets(opportunities, topic, content_type)

        # Step 4: Generate visual plan
        self.update_progress(task, 80)
        plan = self._create_visual_plan(assets, topic)

        self._last_plan = plan
        task.output_data = {
            "visual_plan": plan.to_dict(),
            "opportunities": opportunities,
        }
        task.complete()

        self._logger.info(
            f"Visual planning complete: {plan.asset_count} assets planned, "
            f"estimated cost: ${plan.total_estimated_cost:.2f}"
        )
        return task

    def _parse_sections(
        self,
        sections_data: List[Dict],
        content_data: Dict,
    ) -> List[Dict[str, Any]]:
        """Parse sections from input data.

        Args:
            sections_data: Raw section data.
            content_data: Full content data.

        Returns:
            Parsed sections list.
        """
        if sections_data:
            return sections_data

        # Extract sections from content body
        body = content_data.get("body", "")
        sections = []
        current_heading = "Introduction"
        current_body = []

        for line in body.split("\n"):
            if line.startswith("## "):
                if current_body:
                    sections.append({
                        "heading": current_heading,
                        "body": "\n".join(current_body),
                        "word_count": len(" ".join(current_body).split()),
                    })
                current_heading = line.replace("## ", "").strip()
                current_body = []
            elif line.startswith("# "):
                continue  # Skip H1
            else:
                current_body.append(line)

        # Add last section
        if current_body:
            sections.append({
                "heading": current_heading,
                "body": "\n".join(current_body),
                "word_count": len(" ".join(current_body).split()),
            })

        return sections

    def _identify_opportunities(
        self, sections: List[Dict[str, Any]], total_word_count: int
    ) -> List[Dict[str, Any]]:
        """Identify visual placement opportunities.

        Args:
            sections: Content sections.
            total_word_count: Total content word count.

        Returns:
            List of placement opportunities.
        """
        opportunities = []

        # Always add hero image opportunity
        opportunities.append({
            "type": "hero_image",
            "section_index": 0,
            "reason": "Header image for content",
            "priority": "high",
        })

        # Analyze each section
        cumulative_words = 0
        for i, section in enumerate(sections):
            section_words = section.get("word_count", 0)
            cumulative_words += section_words
            heading = section.get("heading", f"Section {i}")

            # Add section image for longer sections
            if section_words > 200:
                opportunities.append({
                    "type": "section_image",
                    "section_index": i,
                    "reason": f"Break up text in '{heading}' section ({section_words} words)",
                    "priority": "medium",
                })

            # Check for data/statistics
            body = section.get("body", "")
            has_numbers = bool(re.search(r'\d+%|\d+\.\d+|\$[\d,]+', body))
            if has_numbers:
                opportunities.append({
                    "type": "chart",
                    "section_index": i,
                    "reason": f"Visualize data/statistics in '{heading}'",
                    "priority": "medium",
                })

            # Check for lists/steps
            has_list = bool(re.search(r'(?:^|\n)\s*[\d\-\*]\s*[.\):]', body))
            if has_list and section_words > 150:
                opportunities.append({
                    "type": "infographic",
                    "section_index": i,
                    "reason": f"Visualize process/list in '{heading}'",
                    "priority": "low",
                })

            # Check for comparisons
            comparison_words = ["versus", "vs", "compared", "comparison", "difference", "better", "worse"]
            if any(w in body.lower() for w in comparison_words):
                opportunities.append({
                    "type": "comparison_table",
                    "section_index": i,
                    "reason": f"Visualize comparison in '{heading}'",
                    "priority": "medium",
                })

            # Check for quotable content
            sentences = body.split(".")
            long_sentences = [s for s in sentences if len(s.split()) > 15]
            if long_sentences and i > 0 and i < len(sections) - 1:
                opportunities.append({
                    "type": "quote_image",
                    "section_index": i,
                    "reason": f"Highlight key insight from '{heading}'",
                    "priority": "low",
                })

        return opportunities

    def _plan_assets(
        self,
        opportunities: List[Dict[str, Any]],
        topic: str,
        content_type: str,
    ) -> List[VisualAsset]:
        """Plan visual assets from opportunities.

        Args:
            opportunities: Placement opportunities.
            topic: Content topic.
            content_type: Content type.

        Returns:
            List of planned VisualAsset objects.
        """
        # Sort by priority
        priority_order = {"high": 0, "medium": 1, "low": 2}
        sorted_opps = sorted(
            opportunities,
            key=lambda o: priority_order.get(o.get("priority", "low"), 2),
        )

        assets = []
        asset_type_counts: Dict[str, int] = {}

        for opp in sorted_opps:
            if len(assets) >= self._max_images:
                break

            asset_type = opp["type"]
            asset_info = self.ASSET_TYPES.get(asset_type, {})

            # Ensure variety (max 3 of same type)
            type_count = asset_type_counts.get(asset_type, 0)
            if type_count >= 3:
                continue

            # Generate alt text
            section_name = opp.get("reason", "content illustration")
            alt_text = self._generate_alt_text(topic, section_name, asset_type)

            # Determine style
            style = self._suggest_style(asset_type, content_type)

            asset = VisualAsset(
                asset_type=asset_type,
                description=opp.get("reason", f"Visual for {topic}"),
                alt_text=alt_text,
                placement=f"Section {opp['section_index']}",
                section_index=opp["section_index"],
                style=style,
                dimensions=asset_info.get("typical_dimensions"),
                keywords=[topic.lower(), asset_type],
                cost_estimate=asset_info.get("avg_cost", 10.0),
            )

            assets.append(asset)
            asset_type_counts[asset_type] = type_count + 1

        # Ensure minimum images
        if len(assets) < self._min_images:
            for i in range(self._min_images - len(assets)):
                assets.append(VisualAsset(
                    asset_type="section_image",
                    description=f"Additional visual for {topic}",
                    alt_text=self._generate_alt_text(topic, "content overview", "section_image"),
                    placement=f"Section {i}",
                    section_index=i,
                    keywords=[topic.lower()],
                    cost_estimate=15.0,
                ))

        return assets

    def _generate_alt_text(
        self, topic: str, context: str, asset_type: str
    ) -> str:
        """Generate descriptive alt text for an asset.

        Args:
            topic: Content topic.
            context: Context or section description.
            asset_type: Type of visual asset.

        Returns:
            Descriptive alt text string.
        """
        # Clean up context
        context_clean = re.sub(r'[^\w\s]', '', context.lower()).strip()
        if len(context_clean) > 100:
            context_clean = context_clean[:100].rsplit(" ", 1)[0]

        # Use templates with fallback
        templates = self.ALT_TEXT_TEMPLATES
        template_idx = hash(topic + context) % len(templates)
        alt = templates[template_idx].format(
            topic=topic, detail=context_clean
        )

        # Ensure reasonable length
        if len(alt) > 125:
            alt = alt[:122] + "..."

        return alt

    def _suggest_style(self, asset_type: str, content_type: str) -> str:
        """Suggest visual style based on asset and content type.

        Args:
            asset_type: Type of visual asset.
            content_type: Type of content.

        Returns:
            Style suggestion string.
        """
        styles = {
            "hero_image": {
                "blog_post": "Modern, clean with subtle gradient overlay",
                "article": "Professional photo with text overlay area",
                "tutorial": "Step-by-step preview collage",
                "whitepaper": "Corporate style with data elements",
            },
            "section_image": {
                "blog_post": "Lifestyle or conceptual photography",
                "article": "Relevant stock photography",
                "tutorial": "Screenshot or annotated diagram",
                "whitepaper": "Minimalist illustration",
            },
            "infographic": "Clean, branded colors with clear data hierarchy",
            "chart": "Simple, color-coded with clear labels",
            "icon": "Flat design, consistent stroke width",
            "screenshot": "Annotated with arrows and highlights",
            "quote_image": "Branded background with large text",
            "comparison_table": "Side-by-side layout with clear headers",
        }

        if isinstance(styles.get(asset_type), dict):
            return styles[asset_type].get(content_type, "Modern, professional style")
        return styles.get(asset_type, "Clean, professional style")

    def _create_visual_plan(
        self, assets: List[VisualAsset], topic: str
    ) -> VisualPlan:
        """Create the final visual plan.

        Args:
            assets: Planned visual assets.
            topic: Content topic.

        Returns:
            Complete VisualPlan.
        """
        plan = VisualPlan(
            assets=assets,
            color_scheme="Professional palette - blues, grays, white",
            font_suggestions="Headings: Sans-serif bold, Body: Sans-serif regular",
            brand_guidelines="Maintain consistent style across all visuals",
        )

        # Calculate total cost
        plan.total_estimated_cost = sum(a.cost_estimate for a in assets)

        return plan

    @property
    def last_plan(self) -> Optional[VisualPlan]:
        """Get the last generated visual plan."""
        return self._last_plan
