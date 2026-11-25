from __future__ import annotations

import argparse
import json
import random
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
MANIFEST_PATH = RAW_DIR / "manifest.jsonl"
EVAL_DIR = ROOT / "data" / "eval"
POOLS_PATH = EVAL_DIR / "doc_pools.json"
DEV_PATH = EVAL_DIR / "dev.jsonl"
HELD_OUT_PATH = EVAL_DIR / "held_out.jsonl"

FRONTMATTER_RE = re.compile(r"\A---\r?\n.*?\r?\n---\r?\n?", re.DOTALL)
REQUIRED_FIELDS = {"query_id", "query", "access_role", "source_group_id", "evidence"}


def normalized_tokens(text: str) -> list[str]:
    normalized = unicodedata.normalize("NFKC", text).casefold()
    return re.findall(r"[^\W_]+", normalized, flags=re.UNICODE)


def token_containment(quote: str, body: str) -> float:
    q_tokens = normalized_tokens(quote)
    if not q_tokens:
        return 0.0
    available = Counter(normalized_tokens(body))
    expected = Counter(q_tokens)
    contained = sum(min(count, available[tok]) for tok, count in expected.items())
    return contained / len(q_tokens)


def load_manifest() -> dict[str, dict]:
    docs: dict[str, dict] = {}
    with MANIFEST_PATH.open(encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)
            docs[row["doc_id"]] = row
    return docs


def make_pools(seed: int = 42) -> None:
    docs = load_manifest()
    buckets: dict[str, list[dict]] = defaultdict(list)

    for row in docs.values():
        key = f"{row['corpus']}:{row.get('source_type', 'default')}:{row['access_role']}"
        buckets[key].append(row)

    rng = random.Random(seed)
    pools: dict[str, list[dict]] = {"dev": [], "held_out": []}

    for key in sorted(buckets):
        items = sorted(buckets[key], key=lambda r: r["doc_id"])
        rng.shuffle(items)
        mid = len(items) // 2
        pools["dev"].extend(items[:mid])
        pools["held_out"].extend(items[mid:])

    EVAL_DIR.mkdir(parents=True, exist_ok=True)
    payload = {
        "seed": seed,
        "counts": {k: len(v) for k, v in pools.items()},
        "dev": [
            {
                "doc_id": r["doc_id"],
                "source_group_id": r["source_group_id"],
                "corpus": r["corpus"],
                "access_role": r["access_role"],
                "relative_path": r["relative_path"],
                "title": r["title"],
            }
            for r in sorted(pools["dev"], key=lambda x: x["doc_id"])
        ],
        "held_out": [
            {
                "doc_id": r["doc_id"],
                "source_group_id": r["source_group_id"],
                "corpus": r["corpus"],
                "access_role": r["access_role"],
                "relative_path": r["relative_path"],
                "title": r["title"],
            }
            for r in sorted(pools["held_out"], key=lambda x: x["doc_id"])
        ],
    }
    POOLS_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote disjoint document pools to {POOLS_PATH}: dev={len(pools['dev'])}, held_out={len(pools['held_out'])}")


def load_jsonl(path: Path) -> list[dict]:
    records: list[dict] = []
    with path.open(encoding="utf-8") as f:
        for i, line in enumerate(f, start=1):
            if not line.strip():
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{i} invalid JSON: {exc}") from exc
    return records


def verify_eval() -> None:
    if not POOLS_PATH.is_file():
        raise FileNotFoundError(f"Run with --make-pools first ({POOLS_PATH} missing).")

    pools = json.loads(POOLS_PATH.read_text(encoding="utf-8"))
    manifest = load_manifest()
    pool_doc_ids = {
        "dev": {r["doc_id"] for r in pools["dev"]},
        "held_out": {r["doc_id"] for r in pools["held_out"]},
    }

    body_cache: dict[str, str] = {}

    def get_body(doc_id: str) -> str:
        if doc_id not in body_cache:
            rel = manifest[doc_id]["relative_path"]
            raw = (RAW_DIR / rel).read_text(encoding="utf-8")
            body_cache[doc_id] = FRONTMATTER_RE.sub("", raw, count=1)
        return body_cache[doc_id]

    errors: list[str] = []
    split_records: dict[str, list[dict]] = {}

    for split, path in (("dev", DEV_PATH), ("held_out", HELD_OUT_PATH)):
        if not path.is_file():
            errors.append(f"Missing {path}")
            continue
        recs = load_jsonl(path)
        split_records[split] = recs
        seen_ids: set[str] = set()

        for idx, rec in enumerate(recs, start=1):
            prefix = f"{split}:{idx} ({rec.get('query_id', '?')})"
            missing = REQUIRED_FIELDS - rec.keys()
            if missing:
                errors.append(f"{prefix} missing fields: {sorted(missing)}")
                continue
            qid = rec["query_id"]
            if qid in seen_ids:
                errors.append(f"{prefix} duplicate query_id")
            seen_ids.add(qid)

            role = rec["access_role"]
            if role not in {"public", "staff"}:
                errors.append(f"{prefix} invalid access_role={role!r}")

            ev_list = rec["evidence"]
            if not isinstance(ev_list, list) or not ev_list:
                errors.append(f"{prefix} evidence must be a non-empty list")
                continue

            for ev in ev_list:
                if not isinstance(ev, dict) or set(ev.keys()) != {"doc_id", "quote"}:
                    errors.append(f"{prefix} evidence item must have ONLY doc_id and quote")
                    continue
                doc_id, quote = ev["doc_id"], ev["quote"]
                if doc_id not in manifest:
                    errors.append(f"{prefix} unknown doc_id={doc_id!r}")
                    continue
                if doc_id not in pool_doc_ids[split]:
                    errors.append(f"{prefix} doc_id={doc_id!r} belongs to the OTHER split pool!")
                doc_role = manifest[doc_id]["access_role"]
                if role == "public" and doc_role == "staff":
                    errors.append(f"{prefix} public query cites staff doc {doc_id!r}")
                score = token_containment(quote, get_body(doc_id))
                if score < 0.95:
                    errors.append(
                        f"{prefix} quote not found verbatim in {doc_id} (containment={score:.2f}): {quote[:80]!r}"
                    )

    if "dev" in split_records and "held_out" in split_records:
        dev_groups = {r["source_group_id"] for r in split_records["dev"]}
        ho_groups = {r["source_group_id"] for r in split_records["held_out"]}
        overlap = dev_groups & ho_groups
        if overlap:
            errors.append(f"source_group_id overlap between dev and held_out: {sorted(overlap)}")

    if errors:
        print(f"FAILED with {len(errors)} error(s):")
        for e in errors[:30]:
            print(f"  - {e}")
        sys.exit(1)

    for split, recs in split_records.items():
        cats = Counter(r.get("category", "unspecified") for r in recs)
        roles = Counter(r["access_role"] for r in recs)
        multi = sum(1 for r in recs if len(r["evidence"]) > 1)
        print(f"OK {split}: {len(recs)} queries | roles={dict(roles)} | multi_evidence={multi} | categories={dict(cats)}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--make-pools", action="store_true")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if args.make_pools:
        make_pools()
    if args.verify:
        verify_eval()
    if not args.make_pools and not args.verify:
        parser.print_help()


if __name__ == "__main__":
    main()