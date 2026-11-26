from urllib.error import URLError

from production_rag import openai_client
from production_rag.openai_client import OpenAIClient


def test_post_retries_one_connection_handshake_timeout(monkeypatch) -> None:
    calls = 0

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return None

        def read(self):
            return b'{"ok": true}'

    def fake_urlopen(request, timeout):
        nonlocal calls
        calls += 1
        if calls == 1:
            raise URLError(TimeoutError("TLS handshake timeout"))
        return FakeResponse()

    monkeypatch.setattr(openai_client, "urlopen", fake_urlopen)
    monkeypatch.setattr(openai_client, "sleep", lambda _: None)

    result = OpenAIClient(api_key="test")._post("embeddings", {})

    assert result == {"ok": True}
    assert calls == 2
