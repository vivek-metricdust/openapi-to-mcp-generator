# openapi_to_mcp/generator.py

"""
Core logic for generating an MCP server from an OpenAPI specification.
"""

import json
import logging
import time
from pathlib import Path
from typing import Optional

import jinja2
import ollama

from .config import CODE_GENERATION_PROMPT, DEFAULT_OLLAMA_MODEL, OLLAMA_BASE_URL
from .parser import OpenAPISpec, parse_openapi_spec
from .utils import format_python_code

# Set up a logger for this module
logger = logging.getLogger(__name__)


def _get_api_base_url(spec: OpenAPISpec, override_url: Optional[str] = None) -> str:
    """Determines the API base URL from the spec or an override."""
    if override_url:
        logger.info(f"Using user-provided API base URL: {override_url}")
        return override_url.rstrip("/")

    if spec.servers and len(spec.servers) > 0:
        url = spec.servers[0].get("url", "")
        logger.info(f"Using API base URL from spec: {url}")
        return url.rstrip("/")

    logger.warning("No API base URL found in spec. Using a placeholder.")
    return "http://localhost:8000"


def _generate_tools_with_ai(
    openapi_spec: dict, api_base_url: str, model_name: str
) -> str:
    """
    Generates the Python code for MCP tools using a local LLM.
    """
    logger.info(f"Starting code generation with model: {model_name}")

    # Log basic info about the spec
    num_paths = len(openapi_spec.get("paths", {}))
    logger.info(f"Processing OpenAPI spec with {num_paths} endpoints")

    # Convert the spec dict to a JSON string and escape the braces
    # This is crucial to prevent Python's .format() from interpreting them as placeholders.
    logger.debug("Converting OpenAPI spec to JSON string and escaping braces...")
    spec_json_string = json.dumps(openapi_spec)
    escaped_spec_string = spec_json_string.replace("{", "{{").replace("}", "}}")
    logger.debug("Successfully prepared OpenAPI spec for prompt.")

    # --- KEY CHANGE IS HERE ---
    # Use the .format() method to inject the spec and base URL into the prompt's placeholders.
    # This is cleaner and less error-prone than manual string concatenation.
    logger.debug("Formatting prompt with OpenAPI spec and base URL...")
    formatted_prompt = CODE_GENERATION_PROMPT.format(
        openapi_spec=escaped_spec_string, api_base_url=api_base_url
    )
    logger.debug("Prompt prepared, sending to Ollama...")

    try:
        logger.info(
            f"Sending request to Ollama model '{model_name}' (this may take a few minutes)..."
        )
        start_time = time.time()

        response = ollama.chat(
            model=model_name,
            messages=[{"role": "user", "content": formatted_prompt}],
            stream=False,
        )

        processing_time = time.time() - start_time
        logger.info(f"Received response from Ollama in {processing_time:.2f} seconds")

        if not response or "message" not in response or "content" not in response["message"]:
            logger.error("Unexpected response format from Ollama")
            raise ValueError("Received malformed response from Ollama")

        generated_code = response["message"]["content"].strip()

        if not generated_code:
            logger.error("Received empty code generation response")
            raise ValueError("Generated code is empty")

        logger.info(f"Successfully generated {len(generated_code)} characters of code")
        return generated_code

    except Exception as e:
        logger.error(f"Error during code generation: {str(e)}", exc_info=True)
        raise ConnectionError(
            f"Failed to generate code with Ollama at {OLLAMA_BASE_URL}. Error: {str(e)}"
        ) from e


def generate_mcp_server(
    openapi_file_path: str,
    output_file_path: str,
    model_name: Optional[str] = None,
    api_base_url: Optional[str] = None,
) -> None:
    """Main function to generate an MCP server file from an OpenAPI spec."""
    logger.info(f"Parsing OpenAPI spec from: {openapi_file_path}")
    spec = parse_openapi_spec(openapi_file_path)

    model = model_name or DEFAULT_OLLAMA_MODEL
    base_url = _get_api_base_url(spec, api_base_url)

    generated_tools_code = _generate_tools_with_ai(spec.model_dump(), base_url, model)

    logger.info("Rendering final Python file with template.")
    template_loader = jinja2.FileSystemLoader(searchpath=".")
    template_env = jinja2.Environment(loader=template_loader)
    template = template_env.get_template(
        "openapi_to_mcp/templates/mcp_server_template.py.j2"
    )

    output_code = template.render(
        server_info=spec.info,
        source_file=openapi_file_path,
        api_base_url=base_url,
        generated_tools=generated_tools_code,
    )

    logger.info("Formatting generated code with Black.")
    formatted_output_code = format_python_code(output_code)

    logger.info(f"Writing generated server to: {output_file_path}")
    output_path = Path(output_file_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(formatted_output_code)

    logger.info("✅ MCP server generation complete!")