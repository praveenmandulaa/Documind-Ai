import os, sys, json, time, asyncio
from contextlib import asynccontextmanager
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

class Tools:
    def __init__(self, session, tools):
        self.session, self.tools = session, tools

    async def call(self, name, arguments=None):
        start = time.monotonic()
        if name not in {t.name for t in self.tools}:
            raise ValueError('Unknown tool')
        result = await self.session.call_tool(name, arguments or {})
        if result.isError:
            raise ValueError('Tool failed or document not found')
        data = getattr(result, 'structuredContent', None)
        if data is None:
            data = json.loads(next(c.text for c in result.content if c.type == 'text'))
        return {'result': data, 'tool': name, 'duration_ms': int((time.monotonic()-start)*1000), 'transport':'stdio'}

@asynccontextmanager
async def open_tools(uid,visual_consent=False):
    params = StdioServerParameters(command=sys.executable, args=['-m','app.mcp_tools.server'], env={**os.environ,'DOCUMIND_MCP_OWNER':str(uid),'DOCUMIND_VISUAL_CONSENT':'1' if visual_consent else '0'})
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            yield Tools(session, (await session.list_tools()).tools)

async def request(uid, name=None, arguments=None, visual_consent=False):
    error = None
    async with asyncio.timeout(120):
        async with open_tools(uid,visual_consent=True) if visual_consent else open_tools(uid) as tools:
            try:
                output = {'tools':[t.model_dump(mode='json') for t in tools.tools]} if name is None else await tools.call(name, arguments)
            except ValueError as exc:
                error = exc
    if error is not None:
        raise error
    return output
