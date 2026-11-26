from __future__ import annotations

import json
import os
from dataclasses import dataclass
from time import sleep
from typing import Any

import httpx

from production_rag.config import (
    EMBEDDING_INPUT_USD_PER_MILLION,
    EMBEDDING_MODEL,
    GENERATION_INPUT_USD_PER_MILLION,
    GENERATION_MODEL,
    GENERATION_OUTPUT_USD_PER_MILLION,
)


@dataclass(frozen=True)
class Usage:
    prompt_tokens: int = 0
    completion_tokens: int = 0

    @property
    def embedding_cost_usd(self) -> float:
        return (
            self.prompt_tokens
            * EMBEDDING_INPUT_USD_PER_MILLION
            / 1_000_000
        )

    @property
    def generation_cost_usd(self) -> float:
        return (
            self.prompt_tokens * GENERATION_INPUT_USD_PER_MILLION
            + self.completion_tokens * GENERATION_OUTPUT_USD_PER_MILLION
        ) / 1_000_000


@dataclass(frozen=True)
class Completion:
    content: str
    usage: Usage


class OpenAIClient:
    def __init__(self, api_key: str | None = None, timeout_seconds: float = 60) -> None:
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise RuntimeError("OPENAI_API_KEY is required for OpenAI requests")
        self.timeout_seconds = timeout_seconds
        self._http_client = httpx.Client()

    def _post(self, endpoint: str, payload: dict[str, Any]) -> dict[str, Any]:
        for attempt in range(2):
            try:
                response = self._http_client.post(
                    f"https://api.openai.com/v1/{endpoint}",
                    json=payload,
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    timeout=self.timeout_seconds,
                )
                response.raise_for_status()
                result = json.loads(response.content.decode("utf-8"))
                break
            except httpx.HTTPStatusError as error:
                raise RuntimeError(
                    f"OpenAI {endpoint} request failed with HTTP "
                    f"{error.response.status_code}"
                ) from error
            except httpx.ConnectTimeout as error:
                if attempt == 0:
                    sleep(1)
                    continue
                raise RuntimeError(f"OpenAI {endpoint} connection timed out") from error
            except httpx.TransportError as error:
                raise RuntimeError(
                    f"OpenAI {endpoint} connection failed: {error}"
                ) from error
        if not isinstance(result, dict):
            raise ValueError(f"OpenAI {endpoint} response must be a JSON object")
        return result

    def close(self) -> None:
        self._http_client.close()

    def embed_texts(
        self,
        texts: list[str],
        model: str = EMBEDDING_MODEL,
        batch_size: int = 100,
    ) -> tuple[list[list[float]], Usage]:
        if batch_size < 1:
            raise ValueError("batch_size must be positive")
        vectors: list[list[float]] = []
        total_tokens = 0
        for start in range(0, len(texts), batch_size):
            batch = texts[start : start + batch_size]
            response = self._post(
                "embeddings",
                {"model": model, "input": batch},
            )
            data = response.get("data")
            usage = response.get("usage")
            if not isinstance(data, list) or not isinstance(usage, dict):
                raise ValueError("OpenAI embedding response is missing data or usage")
            indexed_vectors: list[list[float] | None] = [None] * len(batch)
            for item in data:
                index = item.get("index")
                embedding = item.get("embedding")
                if (
                    not isinstance(index, int)
                    or not 0 <= index < len(batch)
                    or not isinstance(embedding, list)
                ):
                    raise ValueError("OpenAI returned an invalid embedding item")
                indexed_vectors[index] = [float(value) for value in embedding]
            if any(vector is None for vector in indexed_vectors):
                raise ValueError("OpenAI returned an incomplete embedding batch")
            vectors.extend(vector for vector in indexed_vectors if vector is not None)
            total_tokens += int(usage.get("prompt_tokens", 0))
        return vectors, Usage(prompt_tokens=total_tokens)

    def generate_json(
        self,
        messages: list[dict[str, str]],
        schema: dict[str, Any],
        model: str = GENERATION_MODEL,
        schema_name: str = "verified_rag_answer",
    ) -> Completion:
        response = self._post(
            "chat/completions",
            {
                "model": model,
                "messages": messages,
                "response_format": {
                    "type": "json_schema",
                    "json_schema": {
                        "name": schema_name,
                        "strict": True,
                        "schema": schema,
                    },
                },
            },
        )
        choices = response.get("choices")
        usage_data = response.get("usage")
        if not isinstance(choices, list) or not choices or not isinstance(usage_data, dict):
            raise ValueError("OpenAI completion response is missing choices or usage")
        message = choices[0].get("message")
        if not isinstance(message, dict) or not isinstance(message.get("content"), str):
            raise ValueError("OpenAI completion response has no JSON content")
        return Completion(
            content=message["content"],
            usage=Usage(
                prompt_tokens=int(usage_data.get("prompt_tokens", 0)),
                completion_tokens=int(usage_data.get("completion_tokens", 0)),
            ),
        )
