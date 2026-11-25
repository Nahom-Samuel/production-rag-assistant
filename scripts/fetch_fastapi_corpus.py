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
MANUAL_DST = RAW_DIR / "manual" / "fastapi" / "docs" / "en" / "docs"
ISSUES_DST = RAW_DIR / "tickets" / "public" / "issues"
MANIFEST_PATH = RAW_DIR / "manifest.jsonl"

TARGET_MANUAL_COUNT = 60
TARGET_ISSUE_COUNT = 60

SECTION_QUOTAS = {
    "tutorial": 30,
    "advanced": 16,
    "deployment": 7,
    "how-to": 7,
}

FRONTMATTER_RE = re.compile(r"\A---\r?\n.*?\r?\n---\r?\n?", re.DOTALL)
H1_RE = re.compile(r"^#\s+(.+)$", re.MULTILINE)
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
MENTION_RE = re.compile(r"(?<![A-Za-z0-9_])@[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?")
IP_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
USER_URL_RE = re.compile(
    r"https?://github\.com/(?!fastapi/fastapi\b)[A-Za-z0-9-]+(?:/[A-Za-z0-9._-]+)?"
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


def strip_frontmatter(text: str) -> str:
    return FRONTMATTER_RE.sub("", text, count=1).lstrip("\r\n")


def extract_title(body: str, fallback: str) -> str:
    match = H1_RE.search(body)
    if match:
        title = match.group(1).strip()
        # Clean trailing MkDocs anchor syntax like {#anchor}
        title = re.sub(r"\s*\{#[^}]+\}\s*$", "", title).strip()
        if title:
            return title
    return fallback


def build_frontmatter(doc_id: str, source_uri: str, source_group_id: str, title: str) -> str:
    # JSON-quote strings so colons, brackets, or quotes in titles remain 100% valid YAML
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
        res = subprocess.run(
            ["gh", "auth", "token"],
            capture_output=True,
            text=True,
            check=True,
            timeout=5,
        )
        return res.stdout.strip() or None
    except Exception:
        return None


def gh_get_json(url: str, token: str | None) -> list | dict:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "production-rag-assistant-corpus-fetcher",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_fastapi_manual() -> list[dict]:
    print("Cloning FastAPI docs (sparse shallow clone)...")
    manifest_entries: list[dict] = []

    with tempfile.TemporaryDirectory() as tmp:
        repo_dir = Path(tmp) / "fastapi"
        try:
            subprocess.run(
                [
                    "git", "clone", "--depth", "1", "--filter=blob:none",
                    "--sparse", "https://github.com/fastapi/fastapi.git", str(repo_dir),
                ],
                check=True,
            )
            subprocess.run(
                ["git", "-C", str(repo_dir), "sparse-checkout", "set", "docs/en/docs"],
                check=True,
            )
        except subprocess.CalledProcessError:
            shutil.rmtree(repo_dir, ignore_errors=True)
            subprocess.run(
                ["git", "clone", "--depth", "1", "https://github.com/fastapi/fastapi.git", str(repo_dir)],
                check=True,
            )

        commit_sha = subprocess.check_output(
            ["git", "-C", str(repo_dir), "rev-parse", "HEAD"], text=True
        ).strip()

        src_docs = repo_dir / "docs" / "en" / "docs"
        candidates: dict[str, list[Path]] = {k: [] for k in SECTION_QUOTAS}
        overflow: list[Path] = []

        for md_file in sorted(src_docs.rglob("*.md")):
            rel = md_file.relative_to(src_docs)
            if rel.name == "index.md" and len(rel.parts) == 1:
                continue
            text = md_file.read_text(encoding="utf-8", errors="ignore")
            if len(text) < 1200:
                continue
            top = rel.parts[0]
            if top in candidates:
                candidates[top].append(md_file)
            elif top not in {"release-notes.md", "about", "newsletter.md"}:
                overflow.append(md_file)

        selected: list[Path] = []
        for section, quota in SECTION_QUOTAS.items():
            picked = candidates[section][:quota]
            selected.extend(picked)
            overflow.extend(candidates[section][quota:])

        for extra in overflow:
            if len(selected) >= TARGET_MANUAL_COUNT:
                break
            if extra not in selected:
                selected.append(extra)

        selected = selected[:TARGET_MANUAL_COUNT]

        if MANUAL_DST.exists():
            shutil.rmtree(MANUAL_DST)
        MANUAL_DST.mkdir(parents=True, exist_ok=True)

        for md_file in selected:
            rel = md_file.relative_to(src_docs)
            dst = MANUAL_DST / rel
            dst.parent.mkdir(parents=True, exist_ok=True)

            raw_text = md_file.read_text(encoding="utf-8")
            body = strip_frontmatter(raw_text)
            rel_no_ext = rel.with_suffix("").as_posix()
            slug = slugify(rel_no_ext)

            doc_id = f"fastapi-manual-{slug}"
            source_group_id = f"manual-{slug}"
            source_uri = f"https://github.com/fastapi/fastapi/blob/{commit_sha}/docs/en/docs/{rel.as_posix()}"
            title = extract_title(body, fallback=rel.stem.replace("-", " ").title())

            final_text = build_frontmatter(doc_id, source_uri, source_group_id, title) + body
            dst.write_text(final_text, encoding="utf-8", newline="\n")

            manifest_entries.append(
                {
                    "doc_id": doc_id,
                    "source_group_id": source_group_id,
                    "title": title,
                    "relative_path": dst.relative_to(RAW_DIR).as_posix(),
                    "corpus": "manual",
                    "access_role": "public",
                    "source_type": "official_docs",
                    "source_uri": source_uri,
                    "source_revision": commit_sha,
                    "synthetic": False,
                }
            )

    print(f"Saved {len(manifest_entries)} FastAPI manual pages (commit {commit_sha[:10]}).")
    return manifest_entries


def fetch_public_issues() -> list[dict]:
    token = get_github_token()
    if token:
        print("Fetching 60 public FastAPI issues with GitHub token (full comments enabled)...")
        max_comment_fetches = TARGET_ISSUE_COUNT
    else:
        print("No GITHUB_TOKEN / gh auth found; fetching 48 issues with comments + 12 body-only to stay under 60/hr limit...")
        max_comment_fetches = 48

    ISSUES_DST.mkdir(parents=True, exist_ok=True)
    manifest_entries: list[dict] = []
    collected: list[dict] = []

    page = 1
    while len(collected) < TARGET_ISSUE_COUNT and page <= 6:
        url = (
            "https://api.github.com/repos/fastapi/fastapi/issues"
            f"?state=closed&sort=comments&direction=desc&per_page=100&page={page}"
        )
        items = gh_get_json(url, token)
        if not items:
            break
        for item in items:
            if "pull_request" in item:
                continue
            body = (item.get("body") or "").strip()
            if len(body) < 200 or item.get("comments", 0) < 1:
                continue
            collected.append(item)
            if len(collected) >= TARGET_ISSUE_COUNT:
                break
        page += 1

    for idx, issue in enumerate(collected):
        num = issue["number"]
        title = anonymize(issue.get("title", f"Issue #{num}"))
        body = anonymize(issue.get("body", ""))
        labels = [lbl["name"] for lbl in issue.get("labels", []) if isinstance(lbl, dict)]
        created_at = issue.get("created_at", "")
        updated_at = issue.get("updated_at", "")
        source_uri = issue.get("html_url", f"https://github.com/fastapi/fastapi/issues/{num}")

        comments_md: list[str] = []
        if idx < max_comment_fetches and issue.get("comments_url"):
            try:
                raw_comments = gh_get_json(f"{issue['comments_url']}?per_page=5", token)
                for c_idx, c in enumerate(raw_comments[:4], start=1):
                    c_body = anonymize(c.get("body", ""))
                    if len(c_body) >= 40:
                        comments_md.append(f"### Response {c_idx}\n\n{c_body}\n")
            except urllib.error.HTTPError as exc:
                print(f"  Skipping comments for issue #{num} (HTTP {exc.code})")

        doc_id = f"fastapi-issue-{num}"
        source_group_id = f"public-issue-{num}"

        body_parts = [
            f"# Ticket #{num}: {title}\n",
            f"- **Labels:** {', '.join(labels) if labels else 'none'}",
            f"- **Created:** {created_at}",
            f"- **Status:** {issue.get('state', 'closed')}\n",
            "## User Report\n",
            f"{body}\n",
        ]
        if comments_md:
            body_parts.append("## Resolution / Discussion\n")
            body_parts.extend(comments_md)

        dst = ISSUES_DST / f"issue-{num}.md"
        final_text = build_frontmatter(doc_id, source_uri, source_group_id, title) + "\n".join(body_parts)
        dst.write_text(final_text, encoding="utf-8", newline="\n")

        manifest_entries.append(
            {
                "doc_id": doc_id,
                "source_group_id": source_group_id,
                "title": title,
                "relative_path": dst.relative_to(RAW_DIR).as_posix(),
                "corpus": "ticket",
                "access_role": "public",
                "source_type": "github_issue",
                "source_uri": source_uri,
                "source_revision": updated_at,
                "synthetic": False,
            }
        )

    print(f"Saved {len(manifest_entries)} anonymized FastAPI public issues.")
    return manifest_entries


def main() -> None:
    entries = fetch_fastapi_manual() + fetch_public_issues()
    with MANIFEST_PATH.open("w", encoding="utf-8", newline="\n") as f:
        for entry in entries:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print(f"Wrote {len(entries)} entries to {MANIFEST_PATH}")


if __name__ == "__main__":
    main()