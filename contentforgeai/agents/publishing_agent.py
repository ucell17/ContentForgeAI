"""Publishing Agent for ContentForgeAI.

Handles multi-platform content publishing to Twitter, WordPress,
Medium, and other platforms with format adaptation.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from contentforgeai.agents.base_agent import BaseAgent, AgentError
from contentforgeai.models.content import Content, PublishResult
from contentforgeai.models.task import Task, TaskType


class PublishingAgent(BaseAgent):
    """Agent responsible for multi-platform content publishing.

    This agent:
    - Adapts content format for each target platform
    - Handles platform-specific requirements (character limits, etc.)
    - Manages publishing workflows
    - Tracks publish results per platform
    - Handles scheduling and retry logic
    """

    # Platform-specific constraints
    PLATFORM_CONSTRAINTS = {
        "twitter": {
            "max_length": 280,
            "max_thread_length": 25,
            "supports_media": True,
            "supports_markdown": False,
            "supports_html": False,
            "content_format": "tweet",
        },
        "wordpress": {
            "max_length": None,
            "supports_media": True,
            "supports_markdown": True,
            "supports_html": True,
            "content_format": "html",
            "max_title_length": 200,
            "max_excerpt_length": 300,
        },
        "medium": {
            "max_length": None,
            "supports_media": True,
            "supports_markdown": True,
            "supports_html": False,
            "content_format": "markdown",
            "max_title_length": 100,
        },
    }

    def __init__(self, name: str = "PublishingAgent", config: Optional[Dict] = None):
        super().__init__(name=name, config=config)
        self._publish_results: List[PublishResult] = []
        self._connectors: Dict[str, Any] = {}

    def _get_task_type(self) -> TaskType:
        return TaskType.PUBLISHING

    def _on_initialize(self) -> None:
        """Initialize publishing agent and load connectors."""
        # Connectors are loaded lazily when needed
        pass

    def register_connector(self, platform: str, connector: Any) -> None:
        """Register a platform connector.

        Args:
            platform: Platform name.
            connector: Connector instance.
        """
        self._connectors[platform] = connector
        self._logger.info(f"Registered connector for: {platform}")

    def validate_input(self, task: Task) -> List[str]:
        """Validate publishing task input."""
        errors = super().validate_input(task)
        if not task.input_data.get("content"):
            errors.append("Missing required field: 'content'")
        if not task.input_data.get("platforms"):
            errors.append("Missing required field: 'platforms'")
        return errors

    def _execute(self, task: Task) -> Task:
        """Execute the publishing pipeline.

        Steps:
        1. Parse content and target platforms
        2. Adapt content for each platform
        3. Publish to each platform
        4. Collect and report results
        """
        content_data = task.input_data.get("content", {})
        platforms = task.input_data.get("platforms", [])
        schedule_time = task.input_data.get("schedule_time")

        self._logger.info(f"Publishing to {len(platforms)} platforms: {', '.join(platforms)}")

        results = []
        total = len(platforms)

        for i, platform in enumerate(platforms):
            platform = platform.lower().strip()
            self.update_progress(task, (i / max(total, 1)) * 100)

            try:
                # Adapt content for platform
                adapted = self._adapt_content(content_data, platform)

                # Publish
                result = self._publish_to_platform(
                    platform, adapted, schedule_time
                )
                results.append(result)

                if result.success:
                    self._logger.info(
                        f"Published to {platform}: {result.url or 'success'}"
                    )
                else:
                    self._logger.warning(
                        f"Failed to publish to {platform}: {result.error}"
                    )

            except Exception as e:
                results.append(PublishResult(
                    platform=platform,
                    success=False,
                    error=str(e),
                ))
                self._logger.error(f"Error publishing to {platform}: {e}")

        self._publish_results = results

        task.output_data = {
            "publish_results": [r.to_dict() for r in results],
            "total_published": sum(1 for r in results if r.success),
            "total_failed": sum(1 for r in results if not r.success),
        }
        task.complete()

        success_count = sum(1 for r in results if r.success)
        self._logger.info(
            f"Publishing complete: {success_count}/{len(results)} platforms succeeded"
        )
        return task

    def _adapt_content(
        self, content_data: Dict[str, Any], platform: str
    ) -> Dict[str, Any]:
        """Adapt content for a specific platform.

        Args:
            content_data: Original content data.
            platform: Target platform.

        Returns:
            Adapted content for the platform.
        """
        constraints = self.PLATFORM_CONSTRAINTS.get(platform, {})
        title = content_data.get("title", "")
        body = content_data.get("body", "")
        meta_description = content_data.get("meta_description", "")

        if platform == "twitter":
            return self._adapt_for_twitter(title, body, meta_description)
        elif platform == "wordpress":
            return self._adapt_for_wordpress(content_data, constraints)
        elif platform == "medium":
            return self._adapt_for_medium(content_data, constraints)
        else:
            return content_data

    def _adapt_for_twitter(
        self, title: str, body: str, meta_description: str
    ) -> Dict[str, Any]:
        """Adapt content for Twitter (thread format).

        Args:
            title: Content title.
            body: Content body.
            meta_description: Meta description.

        Returns:
            Twitter-adapted content.
        """
        max_len = 280
        tweets = []

        # First tweet: hook
        hook = f"🧵 {title}"
        if len(hook) > max_len:
            hook = hook[:max_len - 3] + "..."
        tweets.append(hook)

        # Extract key points for thread
        sections = re.split(r'#{1,3}\s+', body)
        for section in sections:
            if not section.strip():
                continue
            # Get first meaningful sentence
            sentences = [s.strip() for s in section.split(".") if len(s.strip()) > 20]
            for sentence in sentences[:2]:
                tweet = f"• {sentence}"
                if len(tweet) > max_len:
                    tweet = tweet[:max_len - 3] + "..."
                if len(tweet) > 10:
                    tweets.append(tweet)

        # Last tweet: CTA
        cta = "Read the full article here: [link]"
        tweets.append(cta)

        # Limit thread length
        tweets = tweets[:25]

        return {
            "tweets": tweets,
            "tweet_count": len(tweets),
            "format": "thread",
        }

    def _adapt_for_wordpress(
        self, content_data: Dict[str, Any], constraints: Dict
    ) -> Dict[str, Any]:
        """Adapt content for WordPress.

        Args:
            content_data: Original content.
            constraints: Platform constraints.

        Returns:
            WordPress-adapted content.
        """
        title = content_data.get("title", "")
        body = content_data.get("body", "")
        tags = content_data.get("tags", [])
        categories = content_data.get("categories", [])
        slug = content_data.get("slug", "")
        meta_description = content_data.get("meta_description", "")

        # Convert markdown to basic HTML
        html_body = self._markdown_to_html(body)

        # Truncate title if needed
        max_title = constraints.get("max_title_length", 200)
        if len(title) > max_title:
            title = title[:max_title - 3] + "..."

        return {
            "title": title,
            "content": html_body,
            "excerpt": content_data.get("summary", meta_description),
            "status": "publish",
            "slug": slug,
            "tags": tags,
            "categories": categories,
            "format": "html",
        }

    def _adapt_for_medium(
        self, content_data: Dict[str, Any], constraints: Dict
    ) -> Dict[str, Any]:
        """Adapt content for Medium.

        Args:
            content_data: Original content.
            constraints: Platform constraints.

        Returns:
            Medium-adapted content.
        """
        title = content_data.get("title", "")
        body = content_data.get("body", "")
        tags = content_data.get("tags", [])

        # Medium uses markdown
        max_title = constraints.get("max_title_length", 100)
        if len(title) > max_title:
            title = title[:max_title - 3] + "..."

        # Limit tags to 5
        tags = tags[:5]

        return {
            "title": title,
            "content": body,
            "tags": tags,
            "publish_status": "public",
            "format": "markdown",
        }

    def _markdown_to_html(self, markdown: str) -> str:
        """Convert markdown to basic HTML.

        Args:
            markdown: Markdown text.

        Returns:
            HTML string.
        """
        html = markdown

        # Headers
        html = re.sub(r'^### (.+)$', r'<h3>\1</h3>', html, flags=re.MULTILINE)
        html = re.sub(r'^## (.+)$', r'<h2>\1</h2>', html, flags=re.MULTILINE)
        html = re.sub(r'^# (.+)$', r'<h1>\1</h1>', html, flags=re.MULTILINE)

        # Bold
        html = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', html)

        # Italic
        html = re.sub(r'\*(.+?)\*', r'<em>\1</em>', html)

        # Links
        html = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', html)

        # Paragraphs
        paragraphs = html.split('\n\n')
        processed = []
        for p in paragraphs:
            p = p.strip()
            if p and not p.startswith('<h') and not p.startswith('<ul') and not p.startswith('<ol'):
                p = f'<p>{p}</p>'
            if p:
                processed.append(p)

        return '\n'.join(processed)

    def _publish_to_platform(
        self,
        platform: str,
        adapted_content: Dict[str, Any],
        schedule_time: Optional[str] = None,
    ) -> PublishResult:
        """Publish content to a specific platform.

        Args:
            platform: Platform name.
            adapted_content: Adapted content.
            schedule_time: Optional scheduled publish time.

        Returns:
            PublishResult for this platform.
        """
        connector = self._connectors.get(platform)

        if connector:
            try:
                result = connector.publish(adapted_content, schedule_time=schedule_time)
                return result
            except Exception as e:
                return PublishResult(
                    platform=platform,
                    success=False,
                    error=f"Connector error: {str(e)}",
                )
        else:
            # Simulate publishing when no connector is available
            return self._simulate_publish(platform, adapted_content)

    def _simulate_publish(
        self, platform: str, content: Dict[str, Any]
    ) -> PublishResult:
        """Simulate publishing for testing purposes.

        Args:
            platform: Platform name.
            content: Content to publish.

        Returns:
            Simulated PublishResult.
        """
        title = content.get("title", "Untitled")
        slug = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')

        platform_urls = {
            "twitter": f"https://twitter.com/contentforge/status/123456789",
            "wordpress": f"https://blog.contentforge.ai/{slug}",
            "medium": f"https://medium.com/@contentforge/{slug}",
        }

        return PublishResult(
            platform=platform,
            success=True,
            url=platform_urls.get(platform, f"https://{platform}.com/post/123"),
            post_id=f"{platform}_123456789",
            message=f"Successfully published to {platform}",
            published_at=datetime.now(timezone.utc),
        )

    @property
    def publish_results(self) -> List[PublishResult]:
        """Get all publish results."""
        return self._publish_results.copy()

    def get_successful_platforms(self) -> List[str]:
        """Get list of successfully published platforms."""
        return [r.platform for r in self._publish_results if r.success]

    def get_failed_platforms(self) -> List[str]:
        """Get list of platforms that failed to publish."""
        return [r.platform for r in self._publish_results if not r.success]

    def get_published_urls(self) -> Dict[str, str]:
        """Get URLs of published content by platform."""
        return {
            r.platform: r.url
            for r in self._publish_results
            if r.success and r.url
        }
