from __future__ import annotations
from langchain_core.language_models import BaseChatModel
from config.settings import get_settings


def build_llm(temperature: float = 0.1) -> BaseChatModel:
    cfg = get_settings()
    if cfg.llm_provider == "anthropic":
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(
            model=cfg.llm_model,
            anthropic_api_key=cfg.anthropic_api_key,
            temperature=temperature,
            max_tokens=8192,
        )
    from langchain_openai import ChatOpenAI
    return ChatOpenAI(
        model=cfg.llm_model,
        openai_api_key=cfg.openai_api_key,
        temperature=temperature,
    )
