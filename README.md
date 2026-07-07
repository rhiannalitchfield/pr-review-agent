# pr-review-agent

An LLM-powered GitHub Actions bot that automatically reviews pull requests using Claude Opus 4.8. On every PR, it fetches the diff, runs an agentic review loop, and posts structured feedback as a comment -- covering security vulnerabilities, suggested test cases, and a plain-English summary.

## How it works

```
Pull Request opened/updated
        │
        ▼
GitHub Actions workflow
        │
        ▼
Fetch PR diff via GitHub API
        │
        ▼
┌─────────────────────────────────┐
│   Agentic review loop           │
│                                 │
│  Claude Opus 4.8                │
│    ├─ Reads diff                │
│    ├─ [tool] get_file_content   │◄── fetches full file from GitHub
│    │     (if more context needed)│    for deeper analysis
│    └─ Returns structured review │
└─────────────────────────────────┘
        │
        ▼
Post review comment to PR
```

The core is an agentic tool-use loop: Claude can call `get_file_content` to fetch any file in the repo at the PR's head SHA when the diff alone isn't enough context. The loop continues until Claude is satisfied and returns its final review.

## Review output

Each review comment contains four sections:

- **Summary** -- plain-English explanation of what the PR does and overall assessment
- **Security Issues** -- findings rated CRITICAL / HIGH / MEDIUM / LOW with specific remediation
- **Suggested Test Cases** -- concrete, numbered test cases referencing specific functions and edge cases
- **Other Observations** -- logic bugs, race conditions, error handling gaps, performance notes

## Setup

### 1. Add the secret

In your GitHub repository: **Settings > Secrets and variables > Actions > New repository secret**

| Name | Value |
|------|-------|
| `ANTHROPIC_API_KEY` | Your Anthropic API key |

`GITHUB_TOKEN` is provided automatically by GitHub Actions -- no extra configuration needed.

### 2. Push this repo

```bash
git remote add origin https://github.com/YOUR_USERNAME/pr-review-agent.git
git push -u origin main
```

The workflow triggers automatically on the next pull request.

## Project structure

```
pr-review-agent/
├── .github/
│   └── workflows/
│       └── ai-review.yml     # GitHub Actions workflow
├── agent/
│   ├── __init__.py
│   ├── github_client.py      # GitHub REST API: fetch diff, post comments
│   ├── prompts.py            # System prompt for the reviewer
│   └── reviewer.py           # Agentic review loop with tool use
├── main.py                   # Entry point
└── requirements.txt
```

## Local testing

```bash
pip install -r requirements.txt

export ANTHROPIC_API_KEY=your_key
export GITHUB_TOKEN=your_pat
export GITHUB_REPOSITORY=owner/repo
export PR_NUMBER=42
export HEAD_SHA=abc1234

python main.py
```

You'll need a GitHub personal access token with `repo` scope for local runs.

## Tech stack

- [Anthropic Python SDK](https://github.com/anthropics/anthropic-sdk-python) -- `claude-opus-4-8` with adaptive thinking and streaming
- GitHub REST API -- PR diffs, file content, PR comments
- GitHub Actions -- CI/CD trigger and secret management
