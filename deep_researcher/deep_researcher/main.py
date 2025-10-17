from __future__ import annotations

import argparse
import asyncio
from typing import Any, Optional

from .config import Settings, load_settings
from .graph import build_workflow


async def run_async(topic: str, settings: Optional[Settings] = None) -> dict[str, Any]:
    """Execute the deep researcher workflow for a given topic."""
    settings = settings or load_settings()
    workflow = build_workflow(settings)
    return await workflow.ainvoke({"messages": [{"role": "user", "content": topic}]})


def run_research(topic: str, settings: Optional[Settings] = None) -> dict[str, Any]:
    """Synchronous convenience wrapper around `run_async`."""
    return asyncio.run(run_async(topic, settings))


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the deep researcher workflow for a topic."
    )
    parser.add_argument("topic", help="Topic for the presentation.")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    result = run_research(args.topic)
    print("Presentation generated.")
    print(f"Introduction:\n{result.get('Introduction', '')}\n")
    print(f"Conclusion:\n{result.get('Conclusion', '')}\n")
    print(f"Slides created: {len(result.get('slides', []))}")


if __name__ == "__main__":
    main()

