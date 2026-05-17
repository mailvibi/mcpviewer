#!/usr/bin/env python3
"""
Example MCP server for testing the inspector.
Run via STDIO:  python3 example_server.py
In inspector:  Command = python3, Args = example_server.py
"""
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Example Server")


@mcp.tool()
def add(a: int, b: int) -> int:
    """Add two numbers together."""
    return a + b


@mcp.tool()
def greet(name: str, formal: bool = False) -> str:
    """Greet someone by name."""
    if formal:
        return f"Good day, {name}."
    return f"Hello, {name}!"


@mcp.tool()
def echo(message: str) -> dict:
    """Echo back a message with metadata."""
    return {"message": message, "length": len(message), "reversed": message[::-1]}


@mcp.resource("info://server")
def server_info() -> str:
    """Server information resource."""
    return "Example MCP Server v1.0 — built for MCP Inspector testing."


@mcp.resource("data://sample")
def sample_data() -> str:
    """Sample JSON data resource."""
    import json
    return json.dumps({
        "users": [
            {"id": 1, "name": "Alice", "role": "admin"},
            {"id": 2, "name": "Bob",   "role": "user"},
        ],
        "total": 2,
    })


@mcp.prompt()
def summarize(text: str) -> str:
    """Generate a summarization prompt for the given text."""
    return f"Please summarize the following text concisely:\n\n{text}"


@mcp.prompt()
def translate(text: str, language: str = "Spanish") -> str:
    """Generate a translation prompt."""
    return f"Translate the following text to {language}:\n\n{text}"


if __name__ == "__main__":
    mcp.run(transport="stdio")
