# GitHub MCP Server

A Model Context Protocol (MCP) server that lets AI assistants interact with GitHub repositories — read files, browse commits, check issues, and more — through a secure, authenticated API.

## What is MCP?

The Model Context Protocol (MCP) is a standard that lets AI models like Claude connect to external tools and data sources. This server exposes GitHub functionality as a set of tools an AI assistant can call directly.

## What this server does

This server connects to the GitHub REST API and exposes the following capabilities to any MCP-compatible AI client:

- Fetch repository information
- List repositories
- Browse files and folders
- Read file contents
- Search code within a repository
- View commit history and diffs
- List and inspect issues

## Architecture

```
MCP Client
    │
    ▼
GitHub MCP Server (Python, mcp SDK v2)
    │
    ▼
GitHub REST API
```

## Available Tools

| Tool | Description |
|---|---|
| `hello_github` | Basic health check |
| `test_github_connection` | Verify GitHub authentication |
| `get_repo_info` | Get details about a repository |
| `list_repositories` | List repositories accessible to the user |
| `list_files` | List files/folders in a repository path |
| `read_file` | Read the content of a specific file |
| `search_code` | Search for code inside a repository |
| `get_commits` | Get latest commits |
| `get_commit` | Get details of a specific commit |
| `get_git_diff` | Get raw diff of a commit |
| `list_issues` | List issues in a repository |
| `get_issue` | Get details of a specific issue |
| `list_available_tools` | List all tools this server offers |

## Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/raj262007/Github-MCP-Server.git
   cd Github-MCP-Server
   ```

2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   venv\Scripts\activate      # Windows
   source venv/bin/activate   # macOS/Linux
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## GitHub Token Setup

1. Go to GitHub → Settings → Developer settings → Personal access tokens → Fine-grained tokens
2. Generate a new token with **read-only** access to:
   - Contents
   - Metadata
   - Issues
3. Copy `.env.example` to `.env` and paste your token:
   ```
   GITHUB_TOKEN=your_token_here
   ```

**Never commit your `.env` file.**

## How to Run

Start the server directly:
```bash
python server.py
```

## How to Test

Use the MCP Inspector for interactive testing:
```bash
mcp dev server.py
```

This opens a web UI where you can call each tool and inspect its response.

## Example Usage

Ask an MCP-connected AI assistant:
> "Show me the latest commits in my repo"

> "What files are in the src folder?"

> "List all open issues"

The AI will call the relevant tool(s) automatically and return structured results.

## Notes

- `search_code` relies on GitHub's code search index, which can lag for small or newly created repositories — results may be empty even when matching code exists.
- All GitHub API errors (rate limits, invalid tokens, missing resources) are handled gracefully and return structured error messages instead of crashing.

## License

MIT License

Copyright (c) 2026 raj262007

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.