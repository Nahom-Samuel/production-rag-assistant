import httpx
import pytest

from production_rag import openai_client
from production_rag.openai_client import OpenAIClient


def test_post_retries_one_connection_handshake_timeout(monkeypatch) -> None:
    calls = 0

    class FakeResponse:
        content = b'{"ok": true}'

        def raise_for_status(self):
            return None

    class FakeHttpClient:
        def post(self, url, **kwargs):
            nonlocal calls
            calls += 1
            if calls == 1:
                raise httpx.ConnectTimeout("TLS handshake timeout")
            return FakeResponse()

        def close(self):
            return None

    monkeypatch.setattr(openai_client.httpx, "Client", FakeHttpClient)
    monkeypatch.setattr(openai_client, "sleep", lambda _: None)

    client = OpenAIClient(api_key="test")
    result = client._post("embeddings", {})

    assert result == {"ok": True}
    assert calls == 2
    client.close()


def test_post_reports_http_status_failures(monkeypatch) -> None:
    class FakeHttpClient:
        def post(self, url, **kwargs):
            request = httpx.Request("POST", url)
            response = httpx.Response(429, request=request)
            raise httpx.HTTPStatusError(
                "rate limited",
                request=request,
                response=response,
            )

        def close(self):
            return None

    monkeypatch.setattr(openai_client.httpx, "Client", FakeHttpClient)
    client = OpenAIClient(api_key="test")
    try:
        with pytest.raises(RuntimeError, match="HTTP 429"):
            client._post("embeddings", {})
    finally:
        client.close()
