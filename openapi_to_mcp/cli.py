# openapi_to_mcp/cli.py

"""
Command-Line Interface (CLI) for the OpenAPI to MCP generator.
"""

import logging
import sys

import click

from .generator import generate_mcp_server

# Configure a basic logger for the CLI
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    stream=sys.stderr,
)

@click.group()
def cli():
    """
    A tool to generate a Model Context Protocol (MCP) server
    from an OpenAPI JSON specification using a local LLM.
    """
    pass

@cli.command()
@click.option(
    "--input", "-i",
    "input_file",
    required=True,
    type=click.Path(exists=True, dir_okay=False, readable=True),
    help="Path to the input OpenAPI JSON file."
)
@click.option(
    "--output", "-o",
    "output_file",
    required=True,
    type=click.Path(dir_okay=False, writable=True),
    help="Path to save the generated MCP server Python file."
)
@click.option(
    "--model", "-m",
    "model_name",
    default=None,
    help="Name of the Ollama model to use (e.g., 'llama3', 'mistral')."
)
@click.option(
    "--api-base-url",
    "api_base_url",
    default=None,
    help="Override the base URL for the target API."
)
@click.option(
    "--verbose", "-v",
    is_flag=True,
    help="Enable verbose logging for debugging."
)
def generate(input_file, output_file, model_name, api_base_url, verbose):
    """
    Generates an MCP server file from an OpenAPI specification.
    """
    if verbose:
        logging.getLogger().setLevel(logging.DEBUG)
        click.echo("Verbose logging enabled.", err=True)

    click.echo(f"🚀 Starting MCP server generation...", err=True)
    click.echo(f"   Input:  {input_file}", err=True)
    click.echo(f"   Output: {output_file}", err=True)
    if model_name:
        click.echo(f"   Model:  {model_name}", err=True)
    if api_base_url:
        click.echo(f"   API URL: {api_base_url}", err=True)
    
    try:
        generate_mcp_server(
            openapi_file_path=input_file,
            output_file_path=output_file,
            model_name=model_name,
            api_base_url=api_base_url
        )
        click.echo(click.style("✅ Success! MCP server generated.", fg="green", bold=True))
    except FileNotFoundError as e:
        click.echo(click.style(f"Error: {e}", fg="red"), err=True)
        sys.exit(1)
    except ValueError as e:
        # Catches validation errors from the parser
        click.echo(click.style(f"Validation Error: {e}", fg="red"), err=True)
        sys.exit(1)
    except ConnectionError as e:
        # Catches errors from Ollama
        click.echo(click.style(f"Connection Error: {e}", fg="red"), err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(click.style(f"An unexpected error occurred: {e}", fg="red"), err=True)
        if verbose:
            # Print the full traceback if verbose mode is on
            import traceback
            traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    cli()