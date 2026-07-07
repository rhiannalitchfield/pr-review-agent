import os
import sys

from agent.github_client import get_pr_diff, get_file_content, post_pr_comment
from agent.reviewer import review_pr


def main() -> None:
    token = os.environ.get("GITHUB_TOKEN")
    repo = os.environ.get("GITHUB_REPOSITORY")
    pr_number_str = os.environ.get("PR_NUMBER")
    head_sha = os.environ.get("HEAD_SHA")

    missing = [k for k, v in {
        "GITHUB_TOKEN": token,
        "GITHUB_REPOSITORY": repo,
        "PR_NUMBER": pr_number_str,
        "HEAD_SHA": head_sha,
    }.items() if not v]

    if missing:
        print(f"Missing required environment variables: {', '.join(missing)}")
        sys.exit(1)

    pr_number = int(pr_number_str)

    print(f"Fetching diff for PR #{pr_number} in {repo}...")
    diff = get_pr_diff(repo, pr_number, token)

    if not diff.strip():
        print("No diff found — skipping review.")
        return

    print(f"Diff is {len(diff)} characters. Running AI review...")

    def fetch_file(path: str) -> str:
        return get_file_content(repo, path, head_sha, token)

    review = review_pr(diff, fetch_file)

    comment_body = (
        "## AI Code Review\n\n"
        f"{review}\n\n"
        "---\n"
        f"*Powered by [Claude Opus 4.8](https://www.anthropic.com) "
        f"via [pr-review-agent](https://github.com/{repo})*"
    )

    print("Posting review comment...")
    url = post_pr_comment(repo, pr_number, comment_body, token)
    print(f"Review posted: {url}")


if __name__ == "__main__":
    main()
