import os
import base64
from dotenv import load_dotenv
import requests
from mcp.server import MCPServer

load_dotenv()

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
GITHUB_API_URL = "https://api.github.com"

mcp = MCPServer("GitHub MCP Server")


# ---------------------------------------------------------------------------
# Core helpers
# ---------------------------------------------------------------------------

def get_github_headers() -> dict:
    if not GITHUB_TOKEN:
        raise ValueError("GITHUB_TOKEN not found. Please set it in .env file.")
    return {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def validate_repo_inputs(owner: str, repo: str):
    """Basic validation for owner/repo inputs."""
    if not owner or not owner.strip():
        raise ValueError("`owner` cannot be empty.")
    if not repo or not repo.strip():
        raise ValueError("`repo` cannot be empty.")


def make_github_request(method: str, endpoint: str, **kwargs) -> requests.Response:
    """
    Centralized GitHub API request handler with rate-limit, timeout,
    connection, and HTTP status error handling.
    """
    headers = kwargs.pop("headers", None) or get_github_headers()
    url = f"{GITHUB_API_URL}{endpoint}"
    response = None
    try:
        response = requests.request(method, url, headers=headers, timeout=10, **kwargs)

        if response.status_code == 403 and response.headers.get("X-RateLimit-Remaining") == "0":
            reset_time = response.headers.get("X-RateLimit-Reset")
            raise RuntimeError(
                f"GitHub API rate limit exceeded. Resets at timestamp {reset_time}."
            )

        response.raise_for_status()
        return response

    except requests.exceptions.Timeout:
        raise RuntimeError("GitHub API request timed out. Please try again.")
    except requests.exceptions.ConnectionError:
        raise RuntimeError("Could not connect to GitHub API. Check your internet connection.")
    except requests.exceptions.HTTPError:
        status = response.status_code if response is not None else "unknown"
        text = response.text[:200] if response is not None else ""
        if status == 404:
            raise RuntimeError("Requested resource not found on GitHub (check owner/repo/path).")
        elif status == 401:
            raise RuntimeError("Invalid or expired GitHub token.")
        elif status == 403:
            raise RuntimeError("Access forbidden. Check token permissions or rate limits.")
        else:
            raise RuntimeError(f"GitHub API error ({status}): {text}")


def error_response(e: Exception) -> dict:
    """Convert any exception into a clean error dict for tool responses."""
    return {"error": str(e)}


# ---------------------------------------------------------------------------
# Phase 1 - Basic test tool
# ---------------------------------------------------------------------------

@mcp.tool()
def hello_github() -> str:
    """Test whether the GitHub MCP Server is working."""
    return "GitHub MCP Server is working!"


# ---------------------------------------------------------------------------
# Phase 2 - Authentication
# ---------------------------------------------------------------------------

@mcp.tool()
def test_github_connection() -> str:
    """Test authentication with GitHub API using the configured token."""
    try:
        response = make_github_request("GET", "/user")
        data = response.json()
        return f"✅ Connected as GitHub user: {data.get('login')}"
    except (ValueError, RuntimeError) as e:
        return f"❌ {str(e)}"


# ---------------------------------------------------------------------------
# Phase 3 - Repository Tools
# ---------------------------------------------------------------------------

@mcp.tool()
def get_repo_info(owner: str, repo: str) -> dict:
    """
    Get information about a specific GitHub repository.

    Args:
        owner: The GitHub username or organization that owns the repo.
        repo: The repository name.
    """
    try:
        validate_repo_inputs(owner, repo)
        response = make_github_request("GET", f"/repos/{owner}/{repo}")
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
    except (ValueError, RuntimeError) as e:
        return error_response(e)


@mcp.tool()
def list_repositories() -> list:
    """List repositories accessible to the authenticated GitHub user."""
    try:
        response = make_github_request("GET", "/user/repos")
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
    except (ValueError, RuntimeError) as e:
        return [error_response(e)]


# ---------------------------------------------------------------------------
# Phase 4 - File Management Tools
# ---------------------------------------------------------------------------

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
        validate_repo_inputs(owner, repo)
        response = make_github_request("GET", f"/repos/{owner}/{repo}/contents/{path}")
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
    except (ValueError, RuntimeError) as e:
        return [error_response(e)]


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
        validate_repo_inputs(owner, repo)
        if not path or not path.strip():
            raise ValueError("`path` cannot be empty.")

        response = make_github_request("GET", f"/repos/{owner}/{repo}/contents/{path}")
        data = response.json()

        if data.get("type") != "file":
            return f"Error: {path} is not a file."

        content = base64.b64decode(data.get("content", "")).decode("utf-8", errors="replace")
        return content
    except (ValueError, RuntimeError) as e:
        return f"Error: {str(e)}"


@mcp.tool()
def search_code(owner: str, repo: str, query: str) -> dict:
    """
    Search for code inside a GitHub repository.

    Note: GitHub's code search index can lag behind for small or
    newly created repositories, so results may be empty even if
    the code exists.

    Args:
        owner: The GitHub username or organization that owns the repo.
        repo: The repository name.
        query: The search keyword or code snippet to look for.
    """
    try:
        validate_repo_inputs(owner, repo)
        if not query or not query.strip():
            raise ValueError("`query` cannot be empty.")

        search_query = f"{query} repo:{owner}/{repo}"
        response = make_github_request("GET", "/search/code", params={"q": search_query})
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
    except (ValueError, RuntimeError) as e:
        return error_response(e)


# ---------------------------------------------------------------------------
# Phase 5 - Commit & History Tools
# ---------------------------------------------------------------------------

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
        validate_repo_inputs(owner, repo)
        if limit < 1 or limit > 100:
            raise ValueError("`limit` must be between 1 and 100.")

        response = make_github_request(
            "GET", f"/repos/{owner}/{repo}/commits", params={"per_page": limit}
        )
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
    except (ValueError, RuntimeError) as e:
        return [error_response(e)]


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
        validate_repo_inputs(owner, repo)
        if not sha or not sha.strip():
            raise ValueError("`sha` cannot be empty.")

        response = make_github_request("GET", f"/repos/{owner}/{repo}/commits/{sha}")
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
    except (ValueError, RuntimeError) as e:
        return error_response(e)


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
        validate_repo_inputs(owner, repo)
        if not sha or not sha.strip():
            raise ValueError("`sha` cannot be empty.")

        diff_headers = {**get_github_headers(), "Accept": "application/vnd.github.diff"}
        response = make_github_request(
            "GET", f"/repos/{owner}/{repo}/commits/{sha}", headers=diff_headers
        )
        return response.text
    except (ValueError, RuntimeError) as e:
        return f"Error: {str(e)}"


# ---------------------------------------------------------------------------
# Phase 6 - Issue Tools
# ---------------------------------------------------------------------------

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
        validate_repo_inputs(owner, repo)
        if state not in ("open", "closed", "all"):
            raise ValueError("`state` must be one of: 'open', 'closed', 'all'.")

        response = make_github_request(
            "GET", f"/repos/{owner}/{repo}/issues", params={"state": state}
        )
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
    except (ValueError, RuntimeError) as e:
        return [error_response(e)]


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
        validate_repo_inputs(owner, repo)
        if issue_number < 1:
            raise ValueError("`issue_number` must be a positive integer.")

        response = make_github_request("GET", f"/repos/{owner}/{repo}/issues/{issue_number}")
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
    except (ValueError, RuntimeError) as e:
        return error_response(e)
    
@mcp.tool()
def list_available_tools() -> list:
    """List all available tools in this GitHub MCP server with a short description of each."""
    return [
        {"tool": "test_github_connection", "description": "Verify GitHub authentication."},
        {"tool": "get_repo_info", "description": "Get details about a specific repository."},
        {"tool": "list_repositories", "description": "List repositories accessible to the authenticated user."},
        {"tool": "list_files", "description": "List files/folders in a repository path."},
        {"tool": "read_file", "description": "Read the content of a specific file."},
        {"tool": "search_code", "description": "Search for code inside a repository."},
        {"tool": "get_commits", "description": "Get the latest commits from a repository."},
        {"tool": "get_commit", "description": "Get details of a specific commit."},
        {"tool": "get_git_diff", "description": "Get the raw diff/patch of a specific commit."},
        {"tool": "list_issues", "description": "List issues from a repository."},
        {"tool": "get_issue", "description": "Get details of a specific issue."},
    ]

if __name__ == "__main__":
    mcp.run()