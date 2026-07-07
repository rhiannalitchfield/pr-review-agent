import requests


def get_pr_diff(repo: str, pr_number: int, token: str) -> str:
    """Fetch the unified diff for a pull request."""
    url = f"https://api.github.com/repos/{repo}/pulls/{pr_number}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github.v3.diff",
    }
    response = requests.get(url, headers=headers)
    response.raise_for_status()
    return response.text


def get_file_content(repo: str, path: str, ref: str, token: str) -> str:
    """Fetch raw file content from GitHub at a specific ref."""
    url = f"https://api.github.com/repos/{repo}/contents/{path}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github.v3.raw",
    }
    response = requests.get(url, headers=headers, params={"ref": ref})
    if response.status_code == 404:
        return f"[File not found: {path}]"
    response.raise_for_status()
    return response.text


def post_pr_comment(repo: str, pr_number: int, body: str, token: str) -> str:
    """Post a comment on a pull request and return its URL."""
    url = f"https://api.github.com/repos/{repo}/issues/{pr_number}/comments"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github.v3+json",
    }
    response = requests.post(url, headers=headers, json={"body": body})
    response.raise_for_status()
    return response.json()["html_url"]
