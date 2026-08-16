import os
from dotenv import load_dotenv
import base64
import requests
from mcp.server import MCPServer

load_dotenv()

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
GITHUB_API_URL = "https://api.github.com"

mcp = MCPServer("GitHub MCP Server")


def get_github_headers():
    if not GITHUB_TOKEN:
        raise ValueError("GITHUB_TOKEN not found. Please set it in .env file.")
    return {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }



@mcp.tool()
def hello_github() -> str:
    """Test whether the GitHub MCP Server is working."""
    return "GitHub MCP Server is working!"


@mcp.tool()
def test_github_connection() -> str:
    """Test authentication with GitHub API using the configured token."""
    try:
        headers = get_github_headers()
        response = requests.get(f"{GITHUB_API_URL}/user", headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()
        return f"✅ Connected as GitHub user: {data.get('login')}"
    except ValueError as e:
        return f"❌ Config error: {str(e)}"
    except requests.exceptions.HTTPError as e:
        return f"❌ GitHub API error: {response.status_code} - {response.text}"
    except requests.exceptions.RequestException as e:
        return f"❌ Connection error: {str(e)}"
@mcp.tool()
def get_repo_info(owner: str, repo: str) -> dict:
    """
    Get information about a specific GitHub repository.

    Args:
        owner: The GitHub username or organization that owns the repo.
        repo: The repository name.
    """
    try:
        headers = get_github_headers()
        response = requests.get(
            f"{GITHUB_API_URL}/repos/{owner}/{repo}", headers=headers, timeout=10
        )
        response.raise_for_status()
        data = response.json()
        return {
            "name": data.get("name"),
            "owner": data.get("owner", {}).get("login"),
            "description": data.get("description"),
            "language": data.get("language"),
            "stars": data.get("stargazers_count"),
            "forks": data.get("forks_count"),
            "default_branch": data.get("default_branch"),
            "url": data.get("html_url"),
        }
    except requests.exceptions.HTTPError:
        return {"error": f"Repository not found or inaccessible: {owner}/{repo}"}
    except requests.exceptions.RequestException as e:
        return {"error": f"Connection error: {str(e)}"}


@mcp.tool()
def list_repositories() -> list:
    """List repositories accessible to the authenticated GitHub user."""
    try:
        headers = get_github_headers()
        response = requests.get(
            f"{GITHUB_API_URL}/user/repos", headers=headers, timeout=10
        )
        response.raise_for_status()
        data = response.json()
        return [
            {
                "name": r.get("name"),
                "owner": r.get("owner", {}).get("login"),
                "private": r.get("private"),
                "language": r.get("language"),
                "stars": r.get("stargazers_count"),
            }
            for r in data
        ]
    except requests.exceptions.HTTPError as e:
        return [{"error": f"GitHub API error: {str(e)}"}]
    except requests.exceptions.RequestException as e:
        return [{"error": f"Connection error: {str(e)}"}]

@mcp.tool()
def list_files(owner: str, repo: str, path: str = "") -> list:
    """
    List files and folders in a GitHub repository path.

    Args:
        owner: The GitHub username or organization that owns the repo.
        repo: The repository name.
        path: The folder path inside the repo (leave empty for root).
    """
    try:
        headers = get_github_headers()
        url = f"{GITHUB_API_URL}/repos/{owner}/{repo}/contents/{path}"
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()

        if isinstance(data, dict):
            data = [data]

        return [
            {
                "name": item.get("name"),
                "path": item.get("path"),
                "type": item.get("type"),
                "size": item.get("size"),
            }
            for item in data
        ]
    except requests.exceptions.HTTPError:
        return [{"error": f"Path not found: {path or '/'} in {owner}/{repo}"}]
    except requests.exceptions.RequestException as e:
        return [{"error": f"Connection error: {str(e)}"}]


@mcp.tool()
def read_file(owner: str, repo: str, path: str) -> str:
    """
    Read the content of a specific file in a GitHub repository.

    Args:
        owner: The GitHub username or organization that owns the repo.
        repo: The repository name.
        path: Full path to the file inside the repo.
    """
    try:
        headers = get_github_headers()
        url = f"{GITHUB_API_URL}/repos/{owner}/{repo}/contents/{path}"
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()

        if data.get("type") != "file":
            return f"Error: {path} is not a file."

        content = base64.b64decode(data.get("content", "")).decode("utf-8", errors="replace")
        return content
    except requests.exceptions.HTTPError:
        return f"Error: File not found: {path} in {owner}/{repo}"
    except requests.exceptions.RequestException as e:
        return f"Error: Connection error: {str(e)}"

@mcp.tool()
def search_code(owner: str, repo: str, query: str) -> dict:
    """
    Search for code inside a GitHub repository.

    Args:
        owner: The GitHub username or organization that owns the repo.
        repo: The repository name.
        query: The search keyword or code snippet to look for.
    """
    try:
        headers = get_github_headers()
        search_query = f"{query} repo:{owner}/{repo}"
        url = f"{GITHUB_API_URL}/search/code"
        response = requests.get(
            url, headers=headers, params={"q": search_query}, timeout=10
        )
        response.raise_for_status()
        data = response.json()

        results = [
            {
                "name": item.get("name"),
                "path": item.get("path"),
                "url": item.get("html_url"),
            }
            for item in data.get("items", [])
        ]

        return {
            "total_count": data.get("total_count"),
            "results": results,
            "raw_query": search_query,
        }
    except requests.exceptions.HTTPError as e:
        return {"error": f"GitHub API error: {str(e)} - {response.text}"}
    except requests.exceptions.RequestException as e:
        return {"error": f"Connection error: {str(e)}"} 

@mcp.tool()
def get_commits(owner: str, repo: str, limit: int = 5) -> list:
    """
    Get the latest commits from a GitHub repository.

    Args:
        owner: The GitHub username or organization that owns the repo.
        repo: The repository name.
        limit: Number of recent commits to fetch (default 5).
    """
    try:
        headers = get_github_headers()
        url = f"{GITHUB_API_URL}/repos/{owner}/{repo}/commits"
        response = requests.get(
            url, headers=headers, params={"per_page": limit}, timeout=10
        )
        response.raise_for_status()
        data = response.json()

        return [
            {
                "sha": item.get("sha", "")[:7],
                "message": item.get("commit", {}).get("message"),
                "author": item.get("commit", {}).get("author", {}).get("name"),
                "date": item.get("commit", {}).get("author", {}).get("date"),
                "url": item.get("html_url"),
            }
            for item in data
        ]
    except requests.exceptions.HTTPError:
        return [{"error": f"Repository or commits not found: {owner}/{repo}"}]
    except requests.exceptions.RequestException as e:
        return [{"error": f"Connection error: {str(e)}"}]


@mcp.tool()
def get_commit(owner: str, repo: str, sha: str) -> dict:
    """
    Get details of a specific commit, including changed files.

    Args:
        owner: The GitHub username or organization that owns the repo.
        repo: The repository name.
        sha: The commit SHA (full or short hash).
    """
    try:
        headers = get_github_headers()
        url = f"{GITHUB_API_URL}/repos/{owner}/{repo}/commits/{sha}"
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()

        files = [
            {
                "filename": f.get("filename"),
                "status": f.get("status"),
                "additions": f.get("additions"),
                "deletions": f.get("deletions"),
            }
            for f in data.get("files", [])
        ]

        return {
            "sha": data.get("sha", "")[:7],
            "message": data.get("commit", {}).get("message"),
            "author": data.get("commit", {}).get("author", {}).get("name"),
            "date": data.get("commit", {}).get("author", {}).get("date"),
            "stats": data.get("stats"),
            "files_changed": files,
        }
    except requests.exceptions.HTTPError:
        return {"error": f"Commit not found: {sha} in {owner}/{repo}"}
    except requests.exceptions.RequestException as e:
        return {"error": f"Connection error: {str(e)}"}


@mcp.tool()
def get_git_diff(owner: str, repo: str, sha: str) -> str:
    """
    Get the raw diff/patch of a specific commit.

    Args:
        owner: The GitHub username or organization that owns the repo.
        repo: The repository name.
        sha: The commit SHA (full or short hash).
    """
    try:
        headers = get_github_headers()
        headers = {**headers, "Accept": "application/vnd.github.diff"}
        url = f"{GITHUB_API_URL}/repos/{owner}/{repo}/commits/{sha}"
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        return response.text
    except requests.exceptions.HTTPError:
        return f"Error: Commit not found: {sha} in {owner}/{repo}"
    except requests.exceptions.RequestException as e:
        return f"Error: Connection error: {str(e)}"
    
@mcp.tool()
def list_issues(owner: str, repo: str, state: str = "open") -> list:
    """
    List issues from a GitHub repository.

    Args:
        owner: The GitHub username or organization that owns the repo.
        repo: The repository name.
        state: Filter by issue state - "open", "closed", or "all" (default "open").
    """
    try:
        headers = get_github_headers()
        url = f"{GITHUB_API_URL}/repos/{owner}/{repo}/issues"
        response = requests.get(
            url, headers=headers, params={"state": state}, timeout=10
        )
        response.raise_for_status()
        data = response.json()

        # GitHub's issues endpoint also returns pull requests; filter them out
        issues = [item for item in data if "pull_request" not in item]

        return [
            {
                "number": item.get("number"),
                "title": item.get("title"),
                "author": item.get("user", {}).get("login"),
                "labels": [label.get("name") for label in item.get("labels", [])],
                "status": item.get("state"),
                "created_at": item.get("created_at"),
                "url": item.get("html_url"),
            }
            for item in issues
        ]
    except requests.exceptions.HTTPError:
        return [{"error": f"Repository not found or inaccessible: {owner}/{repo}"}]
    except requests.exceptions.RequestException as e:
        return [{"error": f"Connection error: {str(e)}"}]


@mcp.tool()
def get_issue(owner: str, repo: str, issue_number: int) -> dict:
    """
    Get details of a specific GitHub issue.

    Args:
        owner: The GitHub username or organization that owns the repo.
        repo: The repository name.
        issue_number: The issue number.
    """
    try:
        headers = get_github_headers()
        url = f"{GITHUB_API_URL}/repos/{owner}/{repo}/issues/{issue_number}"
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()

        return {
            "number": data.get("number"),
            "title": data.get("title"),
            "body": data.get("body"),
            "author": data.get("user", {}).get("login"),
            "labels": [label.get("name") for label in data.get("labels", [])],
            "status": data.get("state"),
            "created_at": data.get("created_at"),
            "comments": data.get("comments"),
            "url": data.get("html_url"),
        }
    except requests.exceptions.HTTPError:
        return {"error": f"Issue #{issue_number} not found in {owner}/{repo}"}
    except requests.exceptions.RequestException as e:
        return {"error": f"Connection error: {str(e)}"}

if __name__ == "__main__":
    mcp.run()


