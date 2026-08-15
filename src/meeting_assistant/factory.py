from __future__ import annotations

from collections.abc import Callable

from meeting_assistant.config import AppConfig, default_models_dir
from meeting_assistant.llm.deepseek import DeepSeekClient
from meeting_assistant.llm.openai_completer import OpenAIChatCompleter
from meeting_assistant.pipeline import AssistantPipeline, PipelineEvent
from meeting_assistant.search.tavily_search import TavilyApiBackend, TavilySearch


def build_pipeline(
    config: AppConfig,
    on_event: Callable[[PipelineEvent], None] | None = None,
) -> AssistantPipeline:
    completer = OpenAIChatCompleter(
        api_key=config.deepseek_api_key,
        base_url=config.deepseek_base_url,
        model=config.deepseek_model,
    )
    search = TavilySearch(TavilyApiBackend(config.tavily_api_key))
    return AssistantPipeline(DeepSeekClient(completer), search, on_event=on_event)


def resolve_models_dir(config: AppConfig) -> str:
    return config.models_dir or str(default_models_dir())
