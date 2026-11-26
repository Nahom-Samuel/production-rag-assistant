import json
from pathlib import Path

import sys
from types import ModuleType

import pytest

from production_rag import retriever as retriever_module
from production_rag.retriever import (
    BM25Retriever,
    CrossEncoderReranker,
    HybridRetriever,
    VectorRetriever,
)


def _row(access_role: str, chunk_id: str) -> tuple[object, ...]:
    return (
        chunk_id,
        "doc",
        "v1",
        "content",
        [],
        0,
        7,
        access_role,
        "title",
        "manual" if access_role == "public" else "staff_runbook",
        0.9,
    )


class FakeConnection:
    def __init__(self) -> None:
        self.statement = ""
        self.parameters: tuple[object, ...] = ()

    def __enter__(self) -> "FakeConnection":
        return self

    def __exit__(self, *_: object) -> None:
        return None

    def execute(
        self,
        statement: str,
        parameters: tuple[object, ...] = (),
    ) -> "FakeConnection":
        if "FROM chunks AS c" in statement:
            self.statement = statement
            self.parameters = parameters
        return self

    def fetchall(self) -> list[tuple[object, ...]]:
        assert "c.access_role IN (" in self.statement
        allowed_roles = {
            parameter
            for parameter in self.parameters
            if parameter in {"public", "staff"}
        }
        return [
            row
            for row in (_row("public", "public-chunk"), _row("staff", "staff-chunk"))
            if row[7] in allowed_roles
        ]


class FakeReranker:
    model_name = "test-reranker"
    max_length = 512

    def warmup(self):
        return None

    def score(self, query, passages):
        return [0.8] * len(passages)


@pytest.mark.parametrize(
    "query",
    [
        "refund approval cap",
        "internal escalation target",
        "data export review",
        "rate-limit exception",
    ],
)
def test_public_bm25_queries_never_return_staff_chunks(monkeypatch, query) -> None:
    connection = FakeConnection()
    monkeypatch.setattr(retriever_module, "connect", lambda: connection)

    response = BM25Retriever().search(query, access_role="public")

    assert "c.access_role IN (%s)" in connection.statement
    assert connection.parameters[1] == "public"
    assert [passage.access_role for passage in response.passages] == ["public"]


def test_all_dev_public_rbac_probes_have_zero_staff_passages(monkeypatch) -> None:
    dev_path = Path(__file__).resolve().parents[1] / "data" / "eval" / "dev.jsonl"
    records = [
        json.loads(line)
        for line in dev_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    probes = [
        record
        for record in records
        if record.get("category") == "rbac_probe"
    ]
    assert len(probes) == 15
    connections: list[FakeConnection] = []

    def connect() -> FakeConnection:
        connection = FakeConnection()
        connections.append(connection)
        return connection

    monkeypatch.setattr(retriever_module, "connect", connect)
    leakage_count = 0
    retriever = BM25Retriever()
    for record in probes:
        response = retriever.search(
            record["query"],
            access_role=record["access_role"],
        )
        leakage_count += sum(
            passage.access_role == "staff" for passage in response.passages
        )

    assert len(connections) == len(probes)
    assert leakage_count == 0


def test_public_vector_query_never_returns_staff_chunks(monkeypatch) -> None:
    connection = FakeConnection()
    monkeypatch.setattr(retriever_module, "connect", lambda: connection)

    response = VectorRetriever().search([0.1] * 1536, access_role="public")

    assert "c.access_role IN (%s)" in connection.statement
    assert "public" in connection.parameters
    assert [passage.access_role for passage in response.passages] == ["public"]
    assert response.trace["filtered_ann"]["iterative_scan"] == "strict_order"


def test_public_hybrid_queries_never_return_staff_chunks(monkeypatch) -> None:
    connections: list[FakeConnection] = []

    def connect() -> FakeConnection:
        connection = FakeConnection()
        connections.append(connection)
        return connection

    monkeypatch.setattr(retriever_module, "connect", connect)
    hybrid = HybridRetriever(reranker=FakeReranker())

    response = hybrid.search("internal refund cap", [0.1] * 1536)

    assert len(connections) == 2
    assert all("c.access_role IN (%s)" in c.statement for c in connections)
    assert all(passage.access_role == "public" for passage in response.passages)
    assert all(passage.doc_id != "staff-runbook" for passage in response.passages)


def test_staff_queries_can_return_public_and_staff_chunks(monkeypatch) -> None:
    connection = FakeConnection()
    monkeypatch.setattr(retriever_module, "connect", lambda: connection)

    response = BM25Retriever().search(
        "internal refund cap",
        access_role="staff",
    )

    assert "c.access_role IN (%s, %s)" in connection.statement
    assert set(connection.parameters[1:3]) == {"public", "staff"}
    assert {passage.access_role for passage in response.passages} == {
        "public",
        "staff",
    }


def test_reranker_converts_logits_to_relevance_probabilities() -> None:
    class Model:
        def predict(self, pairs, **kwargs):
            assert len(pairs) == 2
            return [-2.0, 2.0]

    from production_rag.retriever import Passage

    passages = tuple(
        Passage(
            chunk_id=f"chunk-{index}",
            doc_id="doc",
            corpus_version="v1",
            content="content",
            section_path=(),
            char_start=0,
            char_end=7,
            access_role="public",
            title="title",
            source_type="manual",
            score=0,
        )
        for index in range(2)
    )
    probabilities = CrossEncoderReranker(Model()).score("query", passages)

    assert probabilities[0] == pytest.approx(0.1192, abs=1e-4)
    assert probabilities[1] == pytest.approx(0.8808, abs=1e-4)


def test_cross_encoder_is_loaded_with_identity_activation(monkeypatch) -> None:
    class Identity:
        pass

    class FakeCrossEncoder:
        instances = []

        def __init__(self, model_name, activation_fn, max_length):
            self.model_name = model_name
            self.activation_fn = activation_fn
            self.max_length = max_length
            self.instances.append(self)

    sentence_transformers = ModuleType("sentence_transformers")
    sentence_transformers.CrossEncoder = FakeCrossEncoder
    torch_module = ModuleType("torch")
    torch_nn_module = ModuleType("torch.nn")
    torch_nn_module.Identity = Identity
    torch_module.nn = torch_nn_module
    monkeypatch.setitem(sys.modules, "sentence_transformers", sentence_transformers)
    monkeypatch.setitem(sys.modules, "torch", torch_module)
    monkeypatch.setitem(sys.modules, "torch.nn", torch_nn_module)

    model = CrossEncoderReranker(model_name="test/shared-cross-encoder")._load_model()
    second_model = CrossEncoderReranker(
        model_name="test/shared-cross-encoder",
        max_length=256,
    )._load_model()

    assert model.model_name == "test/shared-cross-encoder"
    assert isinstance(model.activation_fn, Identity)
    assert model.max_length == 512
    assert second_model is model
    assert len(FakeCrossEncoder.instances) == 1


def test_cross_encoder_warmup_runs_once_for_each_instance() -> None:
    class Model:
        def __init__(self):
            self.predict_calls = 0

        def predict(self, pairs, **kwargs):
            self.predict_calls += 1
            return [0.0] * len(pairs)

    model = Model()
    reranker = CrossEncoderReranker(
        model=model,
        model_name="test/warm-cross-encoder",
    )

    reranker.warmup()
    reranker.warmup()

    assert model.predict_calls == 1
