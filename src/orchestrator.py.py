"""ContentForgeAI Orchestrator."""
import asyncio, logging, time
from typing import Any
from .agents.research_agent import ResearchAgent
from .agents.writing_agent import WritingAgent
from .agents.seo_agent import SEOAgent
from .agents.visual_planner import VisualPlannerAgent
from .agents.fact_checker import FactCheckerAgent
from .agents.publishing_agent import PublishingAgent
from .agents.analytics_agent import AnalyticsAgent
logger = logging.getLogger(__name__)

class ContentOrchestrator:
    def __init__(self, config: dict[str, Any] | None = None):
        self.config = config or {}
        self.researcher = ResearchAgent(config)
        self.writer = WritingAgent(config)
        self.seo = SEOAgent(config)
        self.visual_planner = VisualPlannerAgent(config)
        self.fact_checker = FactCheckerAgent(config)
        self.publisher = PublishingAgent(config)
        self.analytics = AnalyticsAgent(config)
        self.content_created = 0
        logger.info("ContentOrchestrator initialized with 7 agents")

    async def create_content(self, topic: str, content_type: str = "article",
                              tone: str = "professional", publish: bool = False) -> dict[str, Any]:
        self.content_created += 1
        brief = await self.researcher.research(topic)
        content = self.writer.write(topic, content_type, tone, research_brief={"findings": brief.key_findings})
        seo_report = self.seo.analyze(content.body, topic)
        visuals = self.visual_planner.plan(content.body, content_type)
        fact_check = self.fact_checker.check(content.body)
        result = {"content": {"id": content.content_id, "title": content.title, "words": content.word_count},
                  "seo": seo_report, "visuals": visuals, "fact_check": fact_check}
        if publish:
            pub_result = await self.publisher.publish({"content_id": content.content_id, "body": content.body})
            result["publishing"] = pub_result
        return result

    def get_status(self) -> dict[str, Any]:
        return {"content_created": self.content_created, "agents": {
            "researcher": self.researcher.get_stats(), "writer": self.writer.get_stats(),
            "seo": self.seo.get_stats(), "visual_planner": self.visual_planner.get_stats(),
            "fact_checker": self.fact_checker.get_stats(), "publisher": self.publisher.get_stats(),
            "analytics": self.analytics.get_stats()}}
