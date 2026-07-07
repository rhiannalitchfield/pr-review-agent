from typing import Callable
import anthropic
from .prompts import SYSTEM_PROMPT

TOOLS = [
    {
        "name": "get_file_content",
        "description": (
            "Fetch the full content of a file from the pull request's head branch. "
            "Use this when the diff alone doesn't give you enough context — for example, "
            "to read the full implementation of a class being modified, or to check if "
            "tests already exist for a function."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "File path relative to the repository root, e.g. 'src/auth/middleware.py'",
                },
            },
            "required": ["path"],
        },
    }
]


def review_pr(diff: str, fetch_file_fn: Callable[[str], str]) -> str:
    """
    Run an agentic PR review loop with Claude.

    Claude may call get_file_content to fetch additional context before
    producing its final review. The loop continues until Claude returns
    a text response with stop_reason 'end_turn'.
    """
    client = anthropic.Anthropic()

    messages = [
        {
            "role": "user",
            "content": (
                "Please review this pull request and provide a thorough code review.\n\n"
                f"```diff\n{diff}\n```"
            ),
        }
    ]

    while True:
        with client.messages.stream(
            model="claude-opus-4-8",
            max_tokens=4096,
            thinking={"type": "adaptive"},
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        ) as stream:
            response = stream.get_final_message()

        if response.stop_reason == "tool_use":
            messages.append({"role": "assistant", "content": response.content})

            tool_results = []
            for block in response.content:
                if block.type == "tool_use" and block.name == "get_file_content":
                    path = block.input["path"]
                    print(f"  Claude is fetching: {path}")
                    content = fetch_file_fn(path)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": content,
                    })

            messages.append({"role": "user", "content": tool_results})

        else:
            review_text = "".join(
                block.text for block in response.content if hasattr(block, "text")
            )
            return review_text
