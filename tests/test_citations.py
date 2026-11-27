from production_rag.generation.models import Claim, StructuredAnswer
from production_rag.generation.verifier import quote_is_supported, verify_answer
from production_rag.retriever import Passage


def _passage() -> Passage:
    return Passage(
        chunk_id="chunk-1",
        doc_id="doc-1",
        corpus_version="v1",
        content="FastAPI supports OpenAPI 3.1 specifications by default.",
        section_path=("OpenAPI",),
        char_start=0,
        char_end=55,
        access_role="public",
        title="OpenAPI",
        source_type="manual",
        score=0.9,
    )


def _answer(*claims: Claim) -> StructuredAnswer:
    return StructuredAnswer(
        status="answered",
        abstention_reason=None,
        claims=list(claims),
    )


def test_valid_verbatim_quote_is_kept_without_repair() -> None:
    answer = _answer(
        Claim(
            chunk_id="chunk-1",
            quote="FastAPI supports OpenAPI 3.1 specifications by default.",
            statement="FastAPI uses OpenAPI 3.1 by default.",
        )
    )

    result = verify_answer(answer, (_passage(),), repair=lambda _: [])

    assert result.answer.status == "answered"
    assert len(result.answer.claims) == 1
    assert result.repair_attempts == 0


def test_hallucinated_chunk_id_is_removed_and_abstained() -> None:
    answer = _answer(
        Claim(chunk_id="missing", quote="OpenAPI 3.1", statement="OpenAPI is supported.")
    )

    result = verify_answer(answer, (_passage(),))

    assert result.answer.status == "abstained"
    assert result.answer.claims == []
    assert result.downgraded_to_abstention


def test_misquoted_text_is_not_accepted() -> None:
    answer = _answer(
        Claim(
            chunk_id="chunk-1",
            quote="FastAPI supports OpenAPI 4.0",
            statement="FastAPI supports OpenAPI 4.0.",
        )
    )

    result = verify_answer(answer, (_passage(),))

    assert result.answer.status == "abstained"
    assert result.answer.claims == []


def test_one_targeted_repair_can_replace_an_invalid_claim() -> None:
    answer = _answer(
        Claim(
            chunk_id="chunk-1",
            quote="FastAPI supports OpenAPI 4.0",
            statement="FastAPI supports OpenAPI 4.0.",
        )
    )
    calls = 0

    def repair(invalid: list[Claim]) -> list[Claim]:
        nonlocal calls
        calls += 1
        assert invalid == [answer.claims[0]]
        return [
            Claim(
                chunk_id="chunk-1",
                quote="FastAPI supports OpenAPI 3.1 specifications by default.",
                statement="FastAPI uses OpenAPI 3.1 by default.",
            )
        ]

    result = verify_answer(answer, (_passage(),), repair=repair)

    assert calls == 1
    assert result.repair_attempts == 1
    assert result.answer.status == "answered"
    assert result.answer.claims[0].quote.endswith("by default.")


def test_failed_repair_downgrades_to_abstention_after_one_attempt() -> None:
    answer = _answer(
        Claim(
            chunk_id="missing",
            quote="Not in retrieved context",
            statement="This claim is unsupported.",
        )
    )
    calls = 0

    def repair(invalid: list[Claim]) -> list[Claim]:
        nonlocal calls
        calls += 1
        assert invalid == [answer.claims[0]]
        return [
            Claim(
                chunk_id="missing",
                quote="Still unsupported",
                statement="This claim is still unsupported.",
            )
        ]

    result = verify_answer(answer, (_passage(),), repair=repair)

    assert calls == 1
    assert result.repair_attempts == 1
    assert result.answer.status == "abstained"
    assert result.answer.abstention_reason
    assert result.removed_claim_count == 2


def test_unverified_claim_is_stripped_when_another_claim_is_verified() -> None:
    answer = _answer(
        Claim(
            chunk_id="chunk-1",
            quote="FastAPI supports OpenAPI 3.1 specifications by default.",
            statement="FastAPI uses OpenAPI 3.1 by default.",
        ),
        Claim(
            chunk_id="missing",
            quote="Unsupported quote",
            statement="This claim is unsupported.",
        ),
    )

    result = verify_answer(answer, (_passage(),), repair=lambda _: [])

    assert result.answer.status == "answered"
    assert len(result.answer.claims) == 1
    assert result.removed_claim_count == 1


def test_quote_normalization_and_fuzzy_containment_threshold() -> None:
    passage = "A standard export is limited to 90 days of records."

    assert quote_is_supported("A STANDARD export is limited to 90 days of records.", passage)
    assert quote_is_supported(
        "A standard export is limited to 90 days from records.",
        passage,
    )
    assert not quote_is_supported(
        "A standard export is limited to 90 days from missing records.",
        passage,
    )


def test_explicit_abstention_is_preserved_and_discards_claims() -> None:
    answer = StructuredAnswer(
        status="abstained",
        abstention_reason="The context does not answer this.",
        claims=[
            Claim(
                chunk_id="chunk-1",
                quote="FastAPI supports OpenAPI 3.1",
                statement="FastAPI supports OpenAPI 3.1.",
            )
        ],
    )

    result = verify_answer(answer, (_passage(),), repair=lambda _: [])

    assert result.answer.status == "abstained"
    assert result.answer.claims == []
    assert result.repair_attempts == 0
