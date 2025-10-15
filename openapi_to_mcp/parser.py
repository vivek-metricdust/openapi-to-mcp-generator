# openapi_to_mcp/parser.py

"""
OpenAPI Specification Parser

This module contains the logic to parse and validate an OpenAPI JSON file
and convert it into a structured Python object using Pydantic models.
"""

from __future__ import annotations  # This is crucial for forward references like List["Parameter"]

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, ValidationError


# --- Pydantic Models for OpenAPI Spec ---
# We only model the parts of the spec we need for code generation.

class Schema(BaseModel):
    """Represents a JSON Schema object."""
    type: Optional[str] = None
    properties: Optional[Dict[str, Any]] = None
    required: Optional[List[str]] = None
    items: Optional[Schema] = None # For arrays

class Parameter(BaseModel):
    """Represents an OpenAPI Parameter object."""
    name: str
    in_: str = Field(..., alias="in")  # 'path', 'query', 'header', etc.
    description: Optional[str] = None
    required: bool = False
    schema: Optional[Schema] = Field(None, alias="schema") # Use alias to avoid shadowing BaseModel.schema

class RequestBody(BaseModel):
    """Represents an OpenAPI RequestBody object."""
    content: Dict[str, Any]
    required: bool = False

class Operation(BaseModel):
    """Represents an OpenAPI Operation object (e.g., GET, POST)."""
    operation_id: Optional[str] = None
    summary: Optional[str] = None
    description: Optional[str] = None
    parameters: Optional[List[Parameter]] = []
    request_body: Optional[RequestBody] = None
    # We only care about the 2xx response for schema
    responses: Dict[str, Any]

class PathItem(BaseModel):
    """Represents an OpenAPI Path Item object."""
    summary: Optional[str] = None
    description: Optional[str] = None
    get: Optional[Operation] = None
    put: Optional[Operation] = None
    post: Optional[Operation] = None
    delete: Optional[Operation] = None
    options: Optional[Operation] = None
    head: Optional[Operation] = None
    patch: Optional[Operation] = None
    trace: Optional[Operation] = None

class Info(BaseModel):
    """Represents the OpenAPI Info object."""
    title: str
    version: str
    description: Optional[str] = None

class OpenAPISpec(BaseModel):
    """The root model for the entire OpenAPI specification."""
    openapi: str
    info: Info
    servers: Optional[List[Dict[str, Any]]] = []
    paths: Dict[str, PathItem]


# --- Main Parsing Function ---

def parse_openapi_spec(file_path: str) -> OpenAPISpec:
    """
    Parses an OpenAPI JSON file and validates it.

    Args:
        file_path: The path to the OpenAPI JSON file.

    Returns:
        A validated OpenAPISpec Pydantic model.

    Raises:
        FileNotFoundError: If the file does not exist.
        json.JSONDecodeError: If the file is not valid JSON.
        pydantic.ValidationError: If the JSON does not conform to the OpenAPI structure.
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"OpenAPI specification file not found: {file_path}")

    try:
        with open(path, 'r', encoding='utf-8') as f:
            spec_data = json.load(f)
    except json.JSONDecodeError as e:
        raise json.JSONDecodeError(f"Invalid JSON in file {file_path}: {e.msg}", e.doc, e.pos)

    try:
        # Pydantic will validate the data against our models
        validated_spec = OpenAPISpec(**spec_data)
        return validated_spec
    except ValidationError as e:
        # Provide a more user-friendly error message
        error_msg = (
            f"Failed to validate OpenAPI specification in '{file_path}'.\n"
            f"Please check the structure and required fields.\n"
            f"Details: {e}"
        )
        raise ValueError(error_msg) from e