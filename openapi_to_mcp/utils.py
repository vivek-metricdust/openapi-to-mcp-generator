# openapi_to_mcp/utils.py

"""
Utility functions for the OpenAPI to MCP generator.
"""

import logging
from typing import Optional

import black

# Set up a logger for this module
logger = logging.getLogger(__name__)


def format_python_code(code_string: str) -> str:
    """
    Formats a string of Python code using the Black code formatter.

    Args:
        code_string: The Python code as a string.

    Returns:
        The formatted Python code string. If formatting fails due to
        invalid syntax, it returns the original code string and logs an error.
    """
    if not code_string:
        return ""
    try:
        # Use Black to format the code string.
        # FileMode() ensures it behaves like formatting a file.
        formatted_code = black.format_str(code_string, mode=black.FileMode())
        return formatted_code
    except black.InvalidInput as e:
        # This can happen if the AI generates code with syntax errors
        # that Black cannot parse.
        logger.error(
            f"Could not format generated code due to syntax errors. "
            f"Returning original code. Error: {e}"
        )
        # Return the original, unformatted code to avoid breaking the process.
        return code_string
