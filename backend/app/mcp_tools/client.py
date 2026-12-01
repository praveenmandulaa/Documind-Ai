
import os
import sys
import json
import time
import asyncio

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def request(
    uid: int,
    name: str | None = None,
    arguments: dict | None = None
):
    start = time.monotonic()
    error = None
    output = None

    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "app.mcp_tools.server"],
        env={
            **os.environ,
            "DOCUMIND_MCP_OWNER": str(uid)
        }
    )

    async with asyncio.timeout(120):
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:

                await session.initialize()

                tools = (await session.list_tools()).tools

                if name is None:
                    output = {
                        "tools": [
                            t.model_dump(mode="json")
                            for t in tools
                        ]
                    }

                elif name not in {t.name for t in tools}:
                    error = "Unknown tool"

                else:
                    result = await session.call_tool(
                        name,
                        arguments or {}
                    )

                    if result.isError:
                        error = "Tool failed or document not found"

                    else:
                        data = getattr(
                            result,
                            "structuredContent",
                            None
                        )

                        if data is None:
                            data = json.loads(
                                next(
                                    c.text
                                    for c in result.content
                                    if c.type == "text"
                                )
                            )

                        output = {
                            "result": data,
                            "tool": name,
                            "duration_ms": int(
                                (time.monotonic() - start) * 1000
                            ),
                            "transport": "stdio"
                        }

    # Raise validation errors after MCP session cleanup.
    if error is not None:
        raise ValueError(error)

    return output
