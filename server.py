from mcp.server import MCPServer

mcp = MCPServer("GitHub MCP Server")


@mcp.tool()
def hello_github() -> str:
    """Test whether the GitHub MCP Server is working."""
    return "GitHub MCP Server is working!"


if __name__ == "__main__":
    mcp.run()