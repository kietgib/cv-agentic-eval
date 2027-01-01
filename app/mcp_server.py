"""MCP server (stdio): cho Claude Desktop, IDE... dùng cùng bộ công cụ với trợ lý.

Chạy: uv run --group mcp python -m app.mcp_server
Đọc cấu hình từ .env; ai chạy được lệnh này là có quyền đọc dữ liệu của môi trường đó.
"""

from mcp.server.mcpserver import MCPServer

from app.agent.tools import TOOLS

server = MCPServer("cv-screening")
for tool in TOOLS.values():
    server.add_tool(tool, description=(tool.__doc__ or tool.__name__).strip())

if __name__ == "__main__":
    server.run()
