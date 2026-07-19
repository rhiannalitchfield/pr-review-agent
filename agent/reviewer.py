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


# Cap on how many tool-use rounds Claude may take before we force a final
# answer. Prevents an unbounded loop (and unbounded token spend) if the model
# keeps requesting files instead of concluding.
MAX_TOOL_ROUNDS = 8


def review_pr(diff: str, fetch_file_fn: Callable[[str], str]) -> str:
    """
    Run an agentic PR review loop with Claude.

    Claude may call get_file_content to fetch additional context before
    producing its final review. The loop continues until Claude returns
    a text response with stop_reason 'end_turn', or until MAX_TOOL_ROUNDS
    tool-use rounds have elapsed, whichever comes first.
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

    # Files already fetched this run, so a repeated request is served from
    # cache instead of making another API round trip.
    fetched: dict[str, str] = {}

    for _ in range(MAX_TOOL_ROUNDS):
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
                    if path in fetched:
                        content = fetched[path]
                    else:
                        print(f"  Claude is fetching: {path}")
                        content = fetch_file_fn(path)
                        fetched[path] = content
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": content,
                    })

            messages.append({"role": "user", "content": tool_results})

        else:
            return "".join(
                block.text for block in response.content if hasattr(block, "text")
            )

    # Hit the round cap while still requesting tools. Ask once more for a final
    # review with tools withheld so we always return something usable.
    messages.append({
        "role": "user",
        "content": (
            "Please stop fetching files and provide your final code review now "
            "based on what you have already seen."
        ),
    })
    with client.messages.stream(
        model="claude-opus-4-8",
        max_tokens=4096,
        thinking={"type": "adaptive"},
        system=SYSTEM_PROMPT,
        messages=messages,
    ) as stream:
        response = stream.get_final_message()

    return "".join(
        block.text for block in response.content if hasattr(block, "text")
    )
