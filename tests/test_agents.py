"""Tests for ContentForgeAI agents."""
import pytest

class TestResearchAgent:
    def test_init(self):
        from src.agents.research_agent import ResearchAgent
        agent = ResearchAgent()
        assert agent.researches_conducted == 0
        assert "researches_conducted" in agent.get_stats()

class TestWritingAgent:
    def test_init(self):
        from src.agents.writing_agent import WritingAgent
        agent = WritingAgent()
        assert agent.pieces_generated == 0
        stats = agent.get_stats()
        assert "pieces_generated" in stats

    def test_write(self):
        from src.agents.writing_agent import WritingAgent
        agent = WritingAgent()
        content = agent.write("AI in Healthcare", "article", "professional", 500)
        assert content.word_count > 0
        assert content.content_id is not None

class TestSEOAgent:
    def test_init(self):
        from src.agents.seo_agent import SEOAgent
        agent = SEOAgent()
        assert agent.analyses_performed == 0

    def test_analyze(self):
        from src.agents.seo_agent import SEOAgent
        agent = SEOAgent()
        result = agent.analyze("This is about AI. " * 50, "AI")
        assert "seo_score" in result
        assert result["word_count"] > 0

class TestVisualPlannerAgent:
    def test_init(self):
        from src.agents.visual_planner import VisualPlannerAgent
        agent = VisualPlannerAgent()
        assert agent.plans_created == 0

    def test_plan(self):
        from src.agents.visual_planner import VisualPlannerAgent
        agent = VisualPlannerAgent()
        result = agent.plan("## Section 1\nContent here. " * 20, "article")
        assert "total_visuals" in result

class TestFactCheckerAgent:
    def test_init(self):
        from src.agents.fact_checker import FactCheckerAgent
        agent = FactCheckerAgent()
        assert agent.checks_performed == 0

    def test_check(self):
        from src.agents.fact_checker import FactCheckerAgent
        agent = FactCheckerAgent()
        result = agent.check("According to research, 50% of users prefer AI.")
        assert result["total_claims"] >= 0

class TestPublishingAgent:
    def test_init(self):
        from src.agents.publishing_agent import PublishingAgent
        agent = PublishingAgent()
        assert agent.publishes_count == 0

class TestAnalyticsAgent:
    def test_init(self):
        from src.agents.analytics_agent import AnalyticsAgent
        agent = AnalyticsAgent()
        assert agent.reports_generated == 0

    def test_analyze(self):
        from src.agents.analytics_agent import AnalyticsAgent
        agent = AnalyticsAgent()
        result = agent.analyze_performance("test-123")
        assert "views" in result
