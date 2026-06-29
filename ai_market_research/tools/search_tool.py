from __future__ import annotations
from typing import Any
from langchain.tools import BaseTool
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential
from config.settings import get_settings


class WebSearchTool(BaseTool):
    name: str = "web_search"
    description: str = (
        "Searches the internet for recent market data, news, and reports. "
        "Input: a concise search query string."
    )

    def _run(self, query: str, **kwargs: Any) -> str:
        cfg = get_settings()
        try:
            return self._tavily(query, cfg)
        except Exception as e:
            logger.warning(f"Search failed: {e}")
            return f"Search unavailable: {e}"

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=6))
    def _tavily(self, query: str, cfg: Any) -> str:
        from tavily import TavilyClient
        client = TavilyClient(api_key=cfg.tavily_api_key)
        resp = client.search(
            query=query,
            search_depth="advanced",
            max_results=cfg.max_search_results,
            include_raw_content=True,
        )
        results = resp.get("results", [])
        parts = []
        for i, r in enumerate(results, 1):
            parts.append(
                f"[{i}] {r.get('title','')}\n"
                f"URL: {r.get('url','')}\n"
                f"{r.get('content','')[:700]}"
            )
        return "\n\n---\n\n".join(parts) or "No results."

    async def _arun(self, query: str, **kwargs: Any) -> str:
        return self._run(query, **kwargs)
