from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
MANUAL_DST = RAW_DIR / "manual" / "posthog"
ISSUES_DST = RAW_DIR / "tickets" / "public" / "issues"
HANDBOOK_DST = RAW_DIR / "staff_runbooks" / "posthog"
MANIFEST_PATH = RAW_DIR / "manifest.jsonl"

TARGET_DOCS = 60
TARGET_HANDBOOK = 35
TARGET_ISSUES = 40  # Stays safely under GitHub's 60/hr unauthenticated rate limit

DOC_QUOTAS = {
    "product-analytics": 10,
    "feature-flags": 8,
    "session-replay": 6,
    "experiments": 6,
    "data-warehouse": 6,
    "api": 8,
    "billing": 5,
    "getting-started": 6,
    "libraries": 5,
}

HANDBOOK_QUOTAS = {
    "people": 8,
    "company": 7,
    "engineering": 7,
    "support": 5,
    "cs-and-onboarding": 4,
    "finance": 4,
}

FRONTMATTER_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n?", re.DOTALL)
FM_TITLE_RE = re.compile(r"^title:\s*['\"]?(.+?)['\"]?\s*$", re.MULTILINE)
H1_RE = re.compile(r"^#\s+(.+)$", re.MULTILINE)
FENCED_CODE_RE = re.compile(r"(```.*?```)", re.DOTALL)
IMPORT_EXPORT_RE = re.compile(r"^\s*(?:import|export)\s+.*$", re.MULTILINE)
JSX_SELF_CLOSING_RE = re.compile(r"<[A-Z][A-Za-z0-9._-]*(?:\s+[^>]*)?/>", re.DOTALL)
JSX_OPEN_CLOSE_RE = re.compile(r"</?[A-Z][A-Za-z0-9._-]*(?:\s+[^>]*)?>")
MULTI_BLANK_RE = re.compile(r"\n{3,}")

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
MENTION_RE = re.compile(r"(?<![A-Za-z0-9_])@[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?")
IP_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
USER_URL_RE = re.compile(
    r"https?://github\.com/(?!PostHog/posthog(?:\.com)?\b)[A-Za-z0-9-]+(?:/[A-Za-z0-9._-]+)?"
)


def slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def anonymize(text: str) -> str:
    if not text:
        return ""
    text = EMAIL_RE.sub("[email]", text)
    text = USER_URL_RE.sub("[redacted-github-url]", text)
    text = MENTION_RE.sub("[user]", text)
    text = IP_RE.sub("[ip]", text)
    return text.strip()


def split_frontmatter(raw: str) -> tuple[str | None, str]:
    match = FRONTMATTER_RE.match(raw)
    if not match:
        return None, raw.lstrip("\r\n")
    fm_block = match.group(1)
    title_match = FM_TITLE_RE.search(fm_block)
    title = title_match.group(1).strip() if title_match else None
    body = raw[match.end():].lstrip("\r\n")
    return title, body


def clean_mdx(body: str) -> str:
    parts = FENCED_CODE_RE.split(body)
    cleaned: list[str] = []
    for i, part in enumerate(parts):
        if i % 2 == 1:
            # Keep fenced code blocks untouched
            cleaned.append(part)
        else:
            part = IMPORT_EXPORT_RE.sub("", part)
            part = JSX_SELF_CLOSING_RE.sub("", part)
            part = JSX_OPEN_CLOSE_RE.sub("", part)
            cleaned.append(part)
    text = "".join(cleaned)
    text = MULTI_BLANK_RE.sub("\n\n", text).strip()
    return text


def build_frontmatter(doc_id: str, source_uri: str, source_group_id: str, title: str) -> str:
    return (
        "---\n"
        f"doc_id: {doc_id}\n"
        f"source_uri: {json.dumps(source_uri, ensure_ascii=False)}\n"
        f"source_group_id: {source_group_id}\n"
        f"title: {json.dumps(title, ensure_ascii=False)}\n"
        "---\n"
    )


def get_github_token() -> str | None:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        return token.strip()
    try:
        res = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True, timeout=5)
        return res.stdout.strip() or None
    except Exception:
        return None


def gh_get_json(url: str, token: str | None) -> list | dict:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "posthog-rag-demo-fetcher",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def select_balanced(root_dir: Path, quotas: dict[str, int], target: int) -> list[Path]:
    buckets: dict[str, list[Path]] = {k: [] for k in quotas}
    overflow: list[Path] = []

    files = sorted(list(root_dir.rglob("*.md")) + list(root_dir.rglob("*.mdx")))
    for path in files:
        rel = path.relative_to(root_dir)
        raw = path.read_text(encoding="utf-8", errors="ignore")
        _, body = split_frontmatter(raw)
        if len(clean_mdx(body)) < 1200:
            continue
        top = rel.parts[0] if len(rel.parts) > 1 else "_root"
        if top in buckets:
            buckets[top].append(path)
        else:
            overflow.append(path)

    selected: list[Path] = []
    for section, quota in quotas.items():
        selected.extend(buckets[section][:quota])
        overflow.extend(buckets[section][quota:])

    for extra in overflow:
        if len(selected) >= target:
            break
        if extra not in selected:
            selected.append(extra)

    return selected[:target]


def fetch_posthog_site() -> list[dict]:
    print("Cloning PostHog docs + handbook (sparse shallow clone)...")
    entries: list[dict] = []

    with tempfile.TemporaryDirectory() as tmp:
        repo_dir = Path(tmp) / "posthog.com"
        subprocess.run(
            [
                "git", "clone", "--depth", "1", "--filter=blob:none",
                "--sparse", "https://github.com/PostHog/posthog.com.git", str(repo_dir),
            ],
            check=True,
        )
        subprocess.run(
            ["git", "-C", str(repo_dir), "sparse-checkout", "set", "contents/docs", "contents/handbook"],
            check=True,
        )
        commit_sha = subprocess.check_output(
            ["git", "-C", str(repo_dir), "rev-parse", "HEAD"], text=True
        ).strip()

        configs = [
            ("docs", repo_dir / "contents" / "docs", MANUAL_DST, DOC_QUOTAS, TARGET_DOCS, "manual", "public", "official_docs"),
            ("handbook", repo_dir / "contents" / "handbook", HANDBOOK_DST, HANDBOOK_QUOTAS, TARGET_HANDBOOK, "staff_runbook", "staff", "company_handbook"),
        ]

        for kind, src_root, dst_root, quotas, target, corpus, role, source_type in configs:
            selected = select_balanced(src_root, quotas, target)
            dst_root.mkdir(parents=True, exist_ok=True)
            seen_ids: set[str] = set()

            for path in selected:
                rel = path.relative_to(src_root)
                raw = path.read_text(encoding="utf-8", errors="ignore")
                fm_title, body = split_frontmatter(raw)
                cleaned = clean_mdx(body)

                h1_match = H1_RE.search(cleaned)
                title = fm_title or (h1_match.group(1).strip() if h1_match else rel.stem.replace("-", " ").title())
                if not cleaned.startswith("# "):
                    cleaned = f"# {title}\n\n{cleaned}"

                rel_no_ext = rel.with_suffix("").as_posix()
                slug = slugify(rel_no_ext)
                doc_id = f"posthog-{kind}-{slug}"
                if doc_id in seen_ids:
                    continue
                seen_ids.add(doc_id)

                source_group_id = f"{kind}-{slug}"
                web_path = re.sub(r"/index$", "", rel_no_ext)
                source_uri = f"https://posthog.com/{kind}/{web_path}"

                dst = (dst_root / rel).with_suffix(".md")
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_text(
                    build_frontmatter(doc_id, source_uri, source_group_id, title) + cleaned + "\n",
                    encoding="utf-8",
                    newline="\n",
                )

                entries.append(
                    {
                        "doc_id": doc_id,
                        "source_group_id": source_group_id,
                        "title": title,
                        "relative_path": dst.relative_to(RAW_DIR).as_posix(),
                        "corpus": corpus,
                        "access_role": role,
                        "source_type": source_type,
                        "source_uri": source_uri,
                        "source_revision": commit_sha,
                        "synthetic": False,
                    }
                )
            print(f"Saved {len(seen_ids)} PostHog {kind} pages (access_role={role}).")

    return entries


def fetch_posthog_issues() -> list[dict]:
    token = get_github_token()
    print(f"Fetching {TARGET_ISSUES} public PostHog GitHub issues...")
    ISSUES_DST.mkdir(parents=True, exist_ok=True)
    entries: list[dict] = []
    collected: list[dict] = []

    page = 1
    while len(collected) < TARGET_ISSUES and page <= 5:
        url = (
            "https://api.github.com/repos/PostHog/posthog/issues"
            f"?state=closed&sort=comments&direction=desc&per_page=100&page={page}"
        )
        items = gh_get_json(url, token)
        if not items:
            break
        for item in items:
            if "pull_request" in item:
                continue
            body = (item.get("body") or "").strip()
            if len(body) < 250 or item.get("comments", 0) < 1:
                continue
            collected.append(item)
            if len(collected) >= TARGET_ISSUES:
                break
        page += 1

    for issue in collected:
        num = issue["number"]
        title = anonymize(issue.get("title", f"Issue #{num}"))
        body = anonymize(issue.get("body", ""))
        source_uri = issue.get("html_url", f"https://github.com/PostHog/posthog/issues/{num}")

        comments_md: list[str] = []
        if issue.get("comments_url"):
            try:
                raw_comments = gh_get_json(f"{issue['comments_url']}?per_page=4", token)
                for idx, c in enumerate(raw_comments[:3], start=1):
                    c_body = anonymize(c.get("body", ""))
                    if len(c_body) >= 40:
                        comments_md.append(f"### Response {idx}\n\n{c_body}\n")
            except urllib.error.HTTPError as exc:
                print(f"  Skipping comments for issue #{num} (HTTP {exc.code})")

        doc_id = f"posthog-issue-{num}"
        source_group_id = f"public-issue-{num}"
        parts = [f"# PostHog Issue #{num}: {title}\n", "## User Report\n", f"{body}\n"]
        if comments_md:
            parts.append("## Resolution / Discussion\n")
            parts.extend(comments_md)

        dst = ISSUES_DST / f"issue-{num}.md"
        dst.write_text(
            build_frontmatter(doc_id, source_uri, source_group_id, title) + "\n".join(parts),
            encoding="utf-8",
            newline="\n",
        )
        entries.append(
            {
                "doc_id": doc_id,
                "source_group_id": source_group_id,
                "title": title,
                "relative_path": dst.relative_to(RAW_DIR).as_posix(),
                "corpus": "ticket",
                "access_role": "public",
                "source_type": "github_issue",
                "source_uri": source_uri,
                "source_revision": issue.get("updated_at", ""),
                "synthetic": False,
            }
        )

    print(f"Saved {len(entries)} anonymized PostHog public issues.")
    return entries


def main() -> None:
    # Clean old FastAPI raw docs on this demo branch only
    for sub in ("manual", "tickets", "staff_runbooks"):
        target = RAW_DIR / sub
        if target.exists():
            shutil.rmtree(target)

    entries = fetch_posthog_site() + fetch_posthog_issues()
    with MANIFEST_PATH.open("w", encoding="utf-8", newline="\n") as f:
        for e in entries:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    print(f"Total PostHog corpus ready: {len(entries)} documents written to {MANIFEST_PATH}")


if __name__ == "__main__":
    main()