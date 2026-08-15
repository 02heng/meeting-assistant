from __future__ import annotations

from collections.abc import Iterator


class OpenAIChatCompleter:
    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.deepseek.com",
        model: str = "deepseek-chat",
    ) -> None:
        if not api_key.strip():
            raise ValueError("缺少 DeepSeek API Key")
        from openai import OpenAI

        self._model = model
        self._client = OpenAI(api_key=api_key.strip(), base_url=base_url)

    def complete(self, messages: list[dict[str, str]], *, temperature: float = 0.3) -> str:
        response = self._client.chat.completions.create(
            model=self._model,
            messages=messages,
            temperature=temperature,
            stream=False,
        )
        content = response.choices[0].message.content
        return content or ""

    def stream(self, messages: list[dict[str, str]], *, temperature: float = 0.3) -> Iterator[str]:
        stream = self._client.chat.completions.create(
            model=self._model,
            messages=messages,
            temperature=temperature,
            stream=True,
        )
        for chunk in stream:
            delta = chunk.choices[0].delta.content if chunk.choices else None
            if delta:
                yield delta
