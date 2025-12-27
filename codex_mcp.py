import asyncio
import logging
import os
from dotenv import load_dotenv
from agents import Agent, Runner, set_default_openai_api
from agents.mcp import MCPServerStdio


class DropCodexEventValidationSpam(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        msg = record.getMessage()
        if "Failed to validate notification" in msg:
            return False
        return True

root = logging.getLogger()
root.addFilter(DropCodexEventValidationSpam())
logging.getLogger().setLevel(logging.INFO)

load_dotenv(override=True)
api_key = os.getenv("OPENAI_API_KEY", "").strip()
if not api_key:
    raise RuntimeError("OPENAI_API_KEY is missing or empty")

set_default_openai_api(api_key)


async def main() -> None:
    print("Starting MCP subprocess…")

    async with MCPServerStdio(
        name="Codex CLI",
        params={
            "command": "npx",
            "args": [
                "-y", "@openai/codex", "mcp-server",
                "-c", 'model="gpt-5"',
                "-c", 'sandbox_permissions=["disk-full-write-access"]',
                "-c", 'approval_policy="never"',
                "-c", "interactive=false",
                "-c", 'model="gpt-5"'
            ],
            "env": {
                "OPENAI_API_KEY": api_key,
                "DEBUG": "true",
            },
        },
        client_session_timeout_seconds=180,
    ) as codex_mcp_server:
        print("MCP connected ✅")

        developer_agent = Agent(
            name="Game Developer",
            instructions=(
                "Create a single-file browser game in plain HTML/CSS/JS with no dependencies. "
                "Write it to a file named index.html in the current directory. "
                "Do not ask for confirmation or additional input. "
                "After writing the file, reply with exactly: DONE"
            ),
            mcp_servers=[codex_mcp_server],
        )

        print("Running developer agent…")
        result = await Runner.run(
            developer_agent,
            "Build a tiny game: click falling coins, score increases, misses decrease lives. Keep it simple.",
        )

        print("Agent finished")
        print("Final output:")
        print(result.final_output)

        if os.path.exists("index.html"):
            print("Game created successfully.")
        else:
            print("index.html NOT found - Game creation failed.")

if __name__ == "__main__":
    asyncio.run(main())
