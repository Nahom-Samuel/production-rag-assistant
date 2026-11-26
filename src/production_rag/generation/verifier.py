from __future__ import annotations

import logging
import re
import unicodedata
from bisect import bisect_right
from collections.abc import Callable
from dataclasses import dataclass

from production_rag.generation.models import Claim, StructuredAnswer
from production_rag.retriever import Passage

logger = logging.getLogger(__name__)
_TOKEN_PATTERN = re.compile(r"[^\W_]+", flags=re.UNICODE)


def _normalize(text: str) -> str:
    normalized = unicodedata.normalize("NFKC", text).casefold()
    return " ".join(normalized.split())


def _tokens(text: str) -> list[str]:
    return _TOKEN_PATTERN.findall(unicodedata.normalize("NFKC", text).casefold())


def _fuzzy_containment(quote: str, passage: str) -> float:
    quote_tokens = _tokens(quote)
    passage_tokens = _tokens(passage)
    if not quote_tokens or not passage_tokens:
        return 0.0
    positions: dict[str, list[int]] = {}
    for index, token in enumerate(passage_tokens):
        positions.setdefault(token, []).append(index)
    passage_index = -1
    matched = 0
    for token in quote_tokens:
        token_positions = positions.get(token)
        if token_positions is None:
            continue
        next_position = bisect_right(token_positions, passage_index)
        if next_position < len(token_positions):
            passage_index = token_positions[next_position]
            matched += 1
    return matched / len(quote_tokens)


def quote_is_supported(quote: str, passage: str) -> bool:
    normalized_quote = _normalize(quote)
    normalized_passage = _normalize(passage)
    if normalized_quote and normalized_quote in normalized_passage:
        return True
    return _fuzzy_containment(quote, passage) >= 0.9


def _verified(claim: Claim, passages_by_id: dict[str, Passage]) -> bool:
    passage = passages_by_id.get(claim.chunk_id)
    return passage is not None and quote_is_supported(claim.quote, passage.content)


@dataclass(frozen=True)
class VerificationResult:
    answer: StructuredAnswer
    repair_attempts: int
    removed_claim_count: int
    downgraded_to_abstention: bool

    def trace(self) -> dict[str, int | bool]:
        return {
            "repair_attempts": self.repair_attempts,
            "removed_claim_count": self.removed_claim_count,
            "downgraded_to_abstention": self.downgraded_to_abstention,
        }


RepairClaims = Callable[[list[Claim]], list[Claim]]


def verify_answer(
    answer: StructuredAnswer,
    retrieved: tuple[Passage, ...],
    repair: RepairClaims | None = None,
) -> VerificationResult:
    passages_by_id = {passage.chunk_id: passage for passage in retrieved}
    if answer.status == "abstained":
        return VerificationResult(
            answer=StructuredAnswer(
                status="abstained",
                abstention_reason=answer.abstention_reason,
                claims=[],
            ),
            repair_attempts=0,
            removed_claim_count=len(answer.claims),
            downgraded_to_abstention=False,
        )

    verified_claims = [claim for claim in answer.claims if _verified(claim, passages_by_id)]
    invalid_claims = [claim for claim in answer.claims if not _verified(claim, passages_by_id)]
    repair_attempts = 0
    repaired_claims: list[Claim] = []
    if invalid_claims and repair is not None:
        repair_attempts = 1
        logger.warning(
            "Citation verification failed for %d claim(s); attempting one targeted repair",
            len(invalid_claims),
        )
        repaired_claims = repair(invalid_claims)
        verified_claims.extend(
            claim for claim in repaired_claims if _verified(claim, passages_by_id)
        )

    removed_claim_count = len(invalid_claims) + sum(
        not _verified(claim, passages_by_id) for claim in repaired_claims
    )
    downgraded = answer.status == "answered" and not verified_claims
    status = "abstained" if downgraded else answer.status
    abstention_reason = answer.abstention_reason
    if downgraded:
        abstention_reason = "No generated claim could be verified against retrieved passages."
        logger.warning("All answer claims remained unverified; downgrading to abstention")

    return VerificationResult(
        answer=StructuredAnswer(
            status=status,
            abstention_reason=abstention_reason,
            claims=verified_claims,
        ),
        repair_attempts=repair_attempts,
        removed_claim_count=removed_claim_count,
        downgraded_to_abstention=downgraded,
    )
