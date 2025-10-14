# openapi_to_mcp/__init__.py

"""
OpenAPI to MCP Server Generator

This package converts an OpenAPI JSON specification into a functional
Model Context Protocol (MCP) server using a local Large Language Model.
"""

__version__ = "0.1.0"

# This imports the main function that users will interact with.
# We will create this function in the 'generator.py' file next.
from .generator import generate_mcp_server

# This defines the public API of the package.
# When someone does 'from openapi_to_mcp import *', only what's in __all__ will be imported.
__all__ = ["generate_mcp_server"]
