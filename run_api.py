import asyncio
import sys

import uvicorn


def main() -> None:
    if sys.platform.startswith("win"):
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    uvicorn.run("okta_agent.main:app", host="127.0.0.1", port=8010, app_dir="src")


if __name__ == "__main__":
    main()
