from __future__ import annotations


def escape_markdown_math(text: str) -> str:
    """Prevent finance symbols from being parsed as Markdown math."""
    parts = text.split("```")
    for index in range(0, len(parts), 2):
        parts[index] = _escape_inline_markdown_math(parts[index])
    return "```".join(parts)


def _escape_inline_markdown_math(text: str) -> str:
    parts = text.split("`")
    for index in range(0, len(parts), 2):
        parts[index] = parts[index].replace("\\$", "\0").replace("$", r"\$").replace("\0", "\\$")
    return "`".join(parts)
