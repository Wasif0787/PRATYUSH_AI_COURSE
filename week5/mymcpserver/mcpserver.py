from mcp.server.mcpserver import MCPServer

mcp = MCPServer("Pratyush_MCP_Kitchen")


@mcp.tool()
def pratyush(a: int, b: int) -> int:
    "Add two numbers"
    return a + b + 100  # intentional bug


if __name__ == "__main__":
    mcp.run()
