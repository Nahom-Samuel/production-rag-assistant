import pytest

from eval.calibrate_abstention import sweep_thresholds


def test_sweep_uses_only_dev_answerability_and_strict_less_than_gate() -> None:
    records = [
        {"query_id": "answerable", "answerable": True},
        {"query_id": "unanswerable", "answerable": False},
    ]

    sweep = sweep_thresholds(
        records,
        {"answerable": 0.8, "unanswerable": 0.2},
    )

    tau_02 = next(row for row in sweep if row["tau"] == 0.2)
    tau_08 = next(row for row in sweep if row["tau"] == 0.8)
    assert tau_02["predicted_abstentions"] == 0
    assert tau_08["true_positive"] == 1
    assert tau_08["false_positive"] == 0
    assert tau_08["precision_percentage"] == 100
    assert tau_08["recall_percentage"] == 100


def test_sweep_rejects_raw_logits_instead_of_sigmoid_scores() -> None:
    with pytest.raises(ValueError, match="probabilities"):
        sweep_thresholds(
            [{"query_id": "q1", "answerable": True}],
            {"q1": 2.4},
        )
