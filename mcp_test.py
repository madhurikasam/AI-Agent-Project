
import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from dotenv import load_dotenv
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
SERVER_PATH = BASE_DIR / "mcp_server.py"

print("Python executable:", sys.executable)
print("Server path:", SERVER_PATH)
print("Server exists:", SERVER_PATH.exists())

params = StdioServerParameters(
    command=sys.executable,
    args=["-u", str(SERVER_PATH)],
)

async def main():
    print("Launching MCP server...")

    async with stdio_client(
        params,
        errlog=sys.stderr
    ) as (read, write):

        print("Server process launched!")

        async with ClientSession(read, write) as session:
            print("Initializing MCP session...")

            result = await session.initialize()

            print("MCP connection successful!")
            print("Server information:", result.serverInfo)

            tools = await session.list_tools()

            print("\nAvailable tools:")
            for tool in tools.tools:
                print("-", tool.name, ":", tool.description)

            result = await session.call_tool(
                "list_documents", {}
            )

            print("\nDocuments:")
            for item in result.content:
                if hasattr(item, "text"):
                    print(item.text)

if __name__ == "__main__":
    asyncio.run(main())
