from __future__ import annotations
from typing import Callable
from datetime import date

from crewai import Agent, Crew, Process, Task
from loguru import logger

from config.llm_factory import build_llm
from config.settings import get_settings
from guardrails.validators import agent_timeout, check_safety
from rag.pipeline import query_context
from tools.math_tool import MathCalculatorTool
from tools.search_tool import WebSearchTool

_search = WebSearchTool()
_math = MathCalculatorTool()


def run_crew(
    topic: str,
    session_id: str,
    recipient_email: str,
    log_cb: Callable[[str], None] | None = None,
) -> dict:
    cfg = get_settings()
    llm = build_llm(temperature=0.1)

    def log(msg: str) -> None:
        logger.info(msg)
        if log_cb:
            log_cb(msg)

    log(f"🚀 Starting research: {topic!r}")
    log("🔍 Querying private document context…")
    private_ctx = query_context(topic, session_id)

    # ── Agents ────────────────────────────────────────────────────────────────
    researcher = Agent(
        role="Senior Market Research Analyst",
        goal="Gather comprehensive, up-to-date market intelligence with cited sources.",
        backstory=(
            "15-year veteran market researcher. Expert at finding signal in noise. "
            "Always cites sources. Never invents statistics."
        ),
        tools=[_search],
        llm=llm,
        verbose=True,
        max_iter=8,
        allow_delegation=False,
    )

    analyst = Agent(
        role="Strategic Business Analyst",
        goal="Transform raw data into rigorous SWOT analysis and verified metrics.",
        backstory=(
            "Former McKinsey analyst. Never guesses at numbers — always uses "
            "the calculator tool to verify growth rates and projections."
        ),
        tools=[_math],
        llm=llm,
        verbose=True,
        max_iter=6,
        allow_delegation=False,
    )

    writer = Agent(
        role="Professional Business Report Writer",
        goal="Write a polished, actionable markdown report from the analyst's findings.",
        backstory=(
            "Senior writer for Bloomberg and leading consulting firms. "
            "Reports are concise, data-backed, and immediately actionable."
        ),
        tools=[],
        llm=llm,
        verbose=True,
        max_iter=4,
        allow_delegation=False,
    )

    # ── Tasks ─────────────────────────────────────────────────────────────────
    t1 = Task(
        description=(
            f"Research: **{topic}**\n\n"
            "1. Run 3–4 distinct searches (market size, players, trends, challenges).\n"
            "2. Collect ≥8 high-quality sources with URLs.\n"
            "3. Extract concrete numbers, dates, company names, expert quotes.\n"
            "4. Format as numbered bullet points with source URLs.\n\n"
            f"PRIVATE CONTEXT (uploaded documents):\n{private_ctx}"
        ),
        agent=researcher,
        expected_output="Structured research with ≥8 sourced findings, stats, and company names.",
    )

    t2 = Task(
        description=(
            f"Analyse research findings about: **{topic}**\n\n"
            "1. SWOT analysis (≥3 points per quadrant).\n"
            "2. Extract 5–8 key metrics.\n"
            "3. Use math_calculator tool to verify ALL percentages and CAGR figures.\n"
            "4. Identify 3 major trends and 3 key risks.\n"
            "5. Write a 2–3 paragraph executive summary.\n\n"
            "Return as structured text with clear headings."
        ),
        agent=analyst,
        expected_output="SWOT, verified metrics, trends, risks, executive summary.",
        context=[t1],
    )

    t3 = Task(
        description=(
            f"Write a professional market research report about: **{topic}**\n"
            f"Date: {date.today().strftime('%B %d, %Y')}\n\n"
            "Required structure:\n"
            "# [Topic] – Market Research Report\n"
            "## Executive Summary\n"
            "## Market Overview\n"
            "## Key Players & Competitive Landscape\n"
            "## SWOT Analysis\n"
            "## Market Trends & Forecasts\n"
            "## Key Risks & Challenges\n"
            "## Strategic Recommendations\n"
            "## Sources\n\n"
            "Guidelines: ≥800 words, tables for comparisons, every claim must cite data."
        ),
        agent=writer,
        expected_output="Complete, professionally formatted markdown report ≥800 words.",
        context=[t1, t2],
    )

    crew = Crew(
        agents=[researcher, analyst, writer],
        tasks=[t1, t2, t3],
        process=Process.sequential,
        verbose=True,
    )

    try:
        log("🔬 Agent 1 (Researcher) gathering market data…")
        with agent_timeout(cfg.agent_timeout):
            result = crew.kickoff()

        report = str(result)
        ok, reason = check_safety(report)
        if not ok:
            return {"success": False, "error": reason}

        log("✅ All agents completed.")
        return {"success": True, "topic": topic, "report_markdown": report, "session_id": session_id}

    except TimeoutError as e:
        return {"success": False, "error": f"Timeout: {e}"}
    except RuntimeError as e:
        return {"success": False, "error": f"Loop guard: {e}"}
    except Exception as e:
        logger.exception("Crew failed")
        return {"success": False, "error": str(e)}
