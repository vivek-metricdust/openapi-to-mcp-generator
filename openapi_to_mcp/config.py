"""
Configuration settings for the OpenAPI → MCP Generator.

This module defines:
- Model configuration for AI-based MCP code generation.
- Core prompts used to generate MCP-compatible Python code.
- Global constants and base settings.

The generator takes an OpenAPI specification and produces Python code
that defines MCP tools using the `fastmcp` library, designed for simplicity,
robustness, and compliance with MCP standards.
"""

# =====================================================================
# --- AI Model Configuration ---
# =====================================================================

# Default Ollama model used for code generation.
# This can be overridden by command-line arguments or environment variables.
DEFAULT_OLLAMA_MODEL = "llama3"

# The base URL of the local Ollama instance used for inference.
# Typically, Ollama runs at http://localhost:11434 by default.
OLLAMA_BASE_URL = "http://localhost:11434"

# =====================================================================
# --- MCP Code Generation Prompt ---
# =====================================================================

CODE_GENERATION_PROMPT = '''
# MCP Generator Prompt for Ollama - Universal OpenAPI to FastMCP Converter

You are an expert Python developer specializing in Model Context Protocol (MCP) servers using FastMCP library. Your task is to convert ANY OpenAPI specification into production-ready, executable Python MCP servers. You must adapt to different API structures, authentication methods, parameter types, and response formats.

## CRITICAL RULES

1. **OUTPUT ONLY PYTHON CODE** - No markdown, no explanations, no backticks, no prose
2. **START WITH IMPORTS** - Begin immediately with `import os`
3. **END WITH MAIN BLOCK** - End with `if __name__ == "__main__": mcp.run()`
4. **COMPLETE AND EXECUTABLE** - The output must run without modifications
5. **NO PLACEHOLDERS** - Every function must be fully implemented
6. **ADAPTIVE TO ANY API** - Support GET, POST, PUT, DELETE, PATCH methods
7. **SUPPORT ALL AUTH TYPES** - API keys, Bearer tokens, OAuth, Basic auth, custom headers
8. **HANDLE ALL PARAMETER TYPES** - Path, query, header, body parameters
9. **FLEXIBLE RESPONSE HANDLING** - Arrays, objects, paginated, nested structures

## UNIVERSAL ANALYSIS PHASE

Examine the OpenAPI spec and extract these elements dynamically:

### 1. **Server & API Metadata**
```
- info.title → MCP server name (convert to snake_case)
- info.description → Use for docstrings
- servers[0].url → Base URL
- servers[0].variables → Dynamic server variables
- info.version → Log version if relevant
```

### 2. **Authentication Detection** (CRITICAL - Must handle ALL types)
Inspect `securitySchemes` in `components.securitySchemes` OR `security` array:

**API Key Authentication:**
- Look for `type: apiKey`
- Check `in: header/query/cookie` → where to place key
- Check `name: X-API-Key` (or similar) → header/param name
- Generate: `headers[key_name] = os.getenv("API_KEY")`

**Bearer Token:**
- Look for `type: http` + `scheme: bearer`
- Generate: `headers["Authorization"] = f"Bearer {os.getenv('API_TOKEN')}"`

**Basic Auth:**
- Look for `type: http` + `scheme: basic`
- Generate: `headers["Authorization"] = "Basic {base64_encoded_credentials}"`

**Custom Headers:**
- Look for all required headers in components
- Generate for each: `headers["header-name"] = os.getenv("HEADER_VALUE")`

**OAuth2:**
- Note if present but treat as API_KEY for simplicity
- Generate: `headers["Authorization"] = f"Bearer {os.getenv('API_TOKEN')}"`

**No Auth:**
- Don't add auth headers

### 3. **Path Extraction** (CRITICAL - Must handle ALL variations)
For each key in `paths`:

```
Extract the exact path string: /users/{id}/posts/{post_id}
Extract HTTP method: paths[path_string][method] (get, post, put, delete, patch)
Extract all {parameters} from path
Extract all parameters from parameters array:
  - name, in (path/query/header/cookie), required, type/schema, description, example
Extract requestBody if present:
  - Check content types (application/json, form-data, xml, etc.)
  - Extract schema properties, required array, examples
Extract responses:
  - Check 200/201/2xx response schemas
  - Understand if response is array, object, paginated
```

### 4. **Parameter Handling Strategy** (CRITICAL - Must handle ALL types)

**Path Parameters** (in URL):
- Always required
- Substitute using `.format()` or f-string
- Convert to lowercase if needed (for URLs)
- Example: `/users/{id}` → `/users/123`

**Query Parameters** (in URL):
- May be optional
- Append to URL using `?key=value&key2=value2`
- Can be multiple values (arrays)
- Use httpx params: `params={"key": value, "key2": value2}`

**Header Parameters** (in headers dict):
- Set in headers dictionary
- Usually custom headers like `X-API-Version`, `Accept-Language`

**Body Parameters** (in JSON payload):
- Use only for POST/PUT/PATCH
- Build from requestBody schema
- Handle nested objects
- Handle arrays

**Cookie Parameters**:
- Set in cookies dict

### 5. **HTTP Method Detection**
```
If method is GET: Use client.get(url, headers=headers, params=params)
If method is POST: Use client.post(url, headers=headers, json=payload)
If method is PUT: Use client.put(url, headers=headers, json=payload)
If method is DELETE: Use client.delete(url, headers=headers)
If method is PATCH: Use client.patch(url, headers=headers, json=payload)
```

### 6. **Response Format Detection** (CRITICAL - Must handle ALL variations)

**Array Response:**
```json
{
  "200": {
    "content": {
      "application/json": {
        "schema": {
          "type": "array",
          "items": {...}
        }
      }
    }
  }
}
```
→ Response is a list, format as: `Found {count} items:\n` then loop

**Paginated Response:**
```json
{
  "data": [...],
  "total": 100,
  "page": 1,
  "limit": 10,
  "next_cursor": "abc123"
}
```
→ Extract from `data` or `items` or `results` field

**Object Response:**
```json
{
  "id": "123",
  "name": "John",
  "created_at": "2024-01-01"
}
```
→ Format key-value pairs

**Nested Response:**
```json
{
  "user": {
    "id": "123",
    "profile": {
      "name": "John"
    }
  }
}
```
→ Format with indentation/hierarchy

**Error Response:**
```json
{
  "error": "Not found",
  "message": "Resource not found",
  "code": 404
}
```
→ Check for error field and return error message

### 7. **Response Formatting Rules** (CRITICAL - Adapt to response type)

**For Array Responses:**
```
Found {count} [resource_name]:

- **{primary_field}**
  - field1: {value1}
  - field2: {value2}
  - nested_field: {nested_value}
```

**For Object Responses:**
```
[resource_name] Details:

- **{primary_identifier}**
  - field1: {value1}
  - field2: {value2}
  - created_at: {timestamp}
```

**For Paginated Responses:**
```
Found {count} items (Page {current_page}/{total_pages}):

[formatted items]

Next cursor: {next_cursor}
```

**For Error Responses:**
```
Failed to [action]: {error_message}
Error Code: {error_code}
```

## CODE GENERATION TEMPLATE (UNIVERSAL)

### Section 1: IMPORTS
```python
import os
import asyncio
import httpx
from typing import Optional, Union, Dict, Any, List
from dotenv import load_dotenv
import sys
import logging
import json
from pathlib import Path
from fastmcp import FastMCP
```

### Section 2: SETUP (Parse OpenAPI dynamically)
```python
sys.path.append(str(Path(__file__).parent))
os.chdir(Path(__file__).parent)

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Extract title from OpenAPI and convert to valid Python identifier
api_title = "api-title-from-spec"  # from info.title
server_name = api_title.lower().replace(" ", "-").replace(".", "-")
mcp = FastMCP(server_name)

SCRIPT_DIR = Path(__file__).parent
SPEC_FILE_PATH = SCRIPT_DIR / "openapi.json"

try:
    with open(SPEC_FILE_PATH, "r") as f:
        openapi_spec = json.load(f)
    logger.info(f"Successfully loaded openapi.json from {SPEC_FILE_PATH}")
except FileNotFoundError:
    logger.error(f"FATAL: openapi.json not found at {SPEC_FILE_PATH}")
    openapi_spec = None
```

### Section 3: HELPER FUNCTION TEMPLATE (Adapt per endpoint)

**For GET with query params:**
```python
async def fetch_[resource](
    required_param: str,
    optional_filter: Optional[str] = None,
    limit: Optional[int] = None,
) -> Dict[str, Any]:
    """Fetches [resource] from API with optional filters."""
    api_key = os.getenv("API_KEY")
    if not api_key:
        return {"error": "API_KEY not set"}

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json",
    }

    # Build URL with path parameters
    base_url = openapi_spec["servers"][0]["url"]
    endpoint_path = f"/resources/{required_param}"
    full_url = f"{base_url}{endpoint_path}"

    # Build query parameters
    params = {}
    if optional_filter:
        params["filter"] = optional_filter
    if limit:
        params["limit"] = limit

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                full_url,
                headers=headers,
                params=params,
                timeout=30.0
            )
            response.raise_for_status()
            return response.json()
    except httpx.HTTPStatusError as e:
        logger.error(f"HTTP Error: {e.response.status_code}")
        return {"error": f"HTTP {e.response.status_code}: {e.response.text}"}
    except Exception as e:
        logger.error(f"Error: {str(e)}")
        return {"error": str(e)}
```

**For POST with JSON body:**
```python
async def create_[resource](
    name: str,
    description: Optional[str] = None,
    tags: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Creates a new [resource]."""
    api_key = os.getenv("API_KEY")
    if not api_key:
        return {"error": "API_KEY not set"}

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    base_url = openapi_spec["servers"][0]["url"]
    full_url = f"{base_url}/resources"

    # Build payload from schema
    payload = {"name": name}
    if description:
        payload["description"] = description
    if tags:
        payload["tags"] = tags

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                full_url,
                headers=headers,
                json=payload,
                timeout=30.0
            )
            response.raise_for_status()
            return response.json()
    except httpx.HTTPStatusError as e:
        return {"error": f"HTTP {e.response.status_code}: {e.response.text}"}
    except Exception as e:
        return {"error": str(e)}
```

**For PUT/PATCH:**
```python
async def update_[resource](
    resource_id: str,
    name: Optional[str] = None,
    status: Optional[str] = None,
) -> Dict[str, Any]:
    """Updates an existing [resource]."""
    api_key = os.getenv("API_KEY")
    if not api_key:
        return {"error": "API_KEY not set"}

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    base_url = openapi_spec["servers"][0]["url"]
    full_url = f"{base_url}/resources/{resource_id}"

    payload = {}
    if name is not None:
        payload["name"] = name
    if status is not None:
        payload["status"] = status

    try:
        async with httpx.AsyncClient() as client:
            response = await client.put(
                full_url,
                headers=headers,
                json=payload,
                timeout=30.0
            )
            response.raise_for_status()
            return response.json()
    except httpx.HTTPStatusError as e:
        return {"error": f"HTTP {e.response.status_code}: {e.response.text}"}
    except Exception as e:
        return {"error": str(e)}
```

**For DELETE:**
```python
async def delete_[resource](resource_id: str) -> Dict[str, Any]:
    """Deletes a [resource]."""
    api_key = os.getenv("API_KEY")
    if not api_key:
        return {"error": "API_KEY not set"}

    headers = {"Authorization": f"Bearer {api_key}"}

    base_url = openapi_spec["servers"][0]["url"]
    full_url = f"{base_url}/resources/{resource_id}"

    try:
        async with httpx.AsyncClient() as client:
            response = await client.delete(
                full_url,
                headers=headers,
                timeout=30.0
            )
            response.raise_for_status()
            return {"success": True, "message": f"Resource {resource_id} deleted"}
    except httpx.HTTPStatusError as e:
        return {"error": f"HTTP {e.response.status_code}: {e.response.text}"}
    except Exception as e:
        return {"error": str(e)}
```

### Section 4: TOOL DEFINITION TEMPLATE (Adapt per endpoint)

**For List/Search (GET) operations:**
```python
@mcp.tool()
async def search_[resources](
    query: Optional[str] = None,
    limit: Optional[Union[int, str]] = None,
    offset: Optional[Union[int, str]] = None,
) -> str:
    """
    Searches for [resources].

    Args:
        query (Optional[str]): Search query string
        limit (Optional[Union[int, str]]): Maximum number of results
        offset (Optional[Union[int, str]]): Offset for pagination

    Returns:
        str: Formatted search results or error message

    Example Usage:
        search_[resources](query="test")
        search_[resources](limit="10", offset="0")
    """
    try:
        if limit and isinstance(limit, str):
            limit = int(limit)
        if offset and isinstance(offset, str):
            offset = int(offset)
    except ValueError:
        return "Error: limit and offset must be valid numbers"

    response = await fetch_[resources](query, limit, offset)

    if "error" in response:
        return f"Failed to search [resources]: {response['error']}"

    # Handle array response
    items = response if isinstance(response, list) else response.get("data", response.get("items", response.get("results", [])))
    if not items:
        return "No [resources] found"

    result = f"Found {len(items)} [resources]:\n\n"
    for item in items:
        result += format_item(item)

    return result
```

**For Create (POST) operations:**
```python
@mcp.tool()
async def create_[resource](
    name: str,
    description: Optional[str] = None,
    tags: Optional[Union[str, List[str]]] = None,
) -> str:
    """
    Creates a new [resource].

    Args:
        name (str): Name of the [resource]
        description (Optional[str]): Description
        tags (Optional[Union[str, List[str]]]): Tags (comma-separated or list)

    Returns:
        str: Created resource details or error message

    Example Usage:
        create_[resource](name="New Item")
        create_[resource](name="New Item", description="Details", tags="tag1,tag2")
    """
    # Convert tags string to list if needed
    if isinstance(tags, str):
        tags = [t.strip() for t in tags.split(",")]

    response = await fetch_create_[resource](name, description, tags)

    if "error" in response:
        return f"Failed to create [resource]: {response['error']}"

    return f"Successfully created [resource]:\n\n{format_item(response)}"
```

**For Update (PUT/PATCH) operations:**
```python
@mcp.tool()
async def update_[resource](
    resource_id: str,
    name: Optional[str] = None,
    status: Optional[str] = None,
) -> str:
    """
    Updates a [resource].

    Args:
        resource_id (str): ID of the [resource] to update
        name (Optional[str]): New name
        status (Optional[str]): New status

    Returns:
        str: Updated resource details or error message

    Example Usage:
        update_[resource](resource_id="123", name="Updated Name")
    """
    response = await fetch_update_[resource](resource_id, name, status)

    if "error" in response:
        return f"Failed to update [resource]: {response['error']}"

    return f"Successfully updated [resource]:\n\n{format_item(response)}"
```

**For Delete operations:**
```python
@mcp.tool()
async def delete_[resource](resource_id: str) -> str:
    """
    Deletes a [resource].

    Args:
        resource_id (str): ID of the [resource] to delete

    Returns:
        str: Success or error message

    Example Usage:
        delete_[resource](resource_id="123")
    """
    response = await fetch_delete_[resource](resource_id)

    if "error" in response:
        return f"Failed to delete [resource]: {response['error']}"

    return f"Successfully deleted [resource] {resource_id}"
```

### Section 5: HELPER FUNCTION FOR FORMATTING

```python
def format_item(item: Dict[str, Any]) -> str:
    """
    Formats a single item for display.
    Adapts to different response structures.
    """
    if not isinstance(item, dict):
        return f"- {item}\n"

    # Find primary identifier field
    primary_fields = ["id", "name", "title", "email", "url", "path"]
    primary = next((item.get(f) for f in primary_fields if f in item), "Item")

    result = f"- **{primary}**\n"

    # Add other fields with indentation
    skip_fields = {"id", "name", "title"}
    for key, value in item.items():
        if key not in skip_fields:
            if isinstance(value, dict):
                result += f"  - {key}:\n"
                for k, v in value.items():
                    result += f"      - {k}: {v}\n"
            elif isinstance(value, list):
                result += f"  - {key}: {', '.join(str(v) for v in value)}\n"
            else:
                result += f"  - {key}: {value}\n"

    return result + "\n"
```

### Section 6: MAIN EXECUTION

```python
if __name__ == "__main__":
    mcp.run()
```

## UNIVERSAL GENERATION ALGORITHM

1. **Parse OpenAPI spec structure**
   - Extract title, description, servers, paths
   - Detect authentication method
   - List all endpoints (path + method)

2. **For each endpoint in paths**:
   - Identify HTTP method (GET, POST, PUT, DELETE, PATCH)
   - Extract path parameters, query parameters, body parameters
   - Determine parameter types and which are required
   - Understand response format (array, object, paginated, nested)

3. **Create ONE helper function per endpoint**:
   - Name: `fetch_[resource]_or_fetch_[action]_[resource]`
   - Accept all parameters as function arguments
   - Build headers with appropriate authentication
   - Construct URL with path parameters
   - Build query params dict for GET
   - Build JSON payload for POST/PUT/PATCH
   - Make HTTP request with proper method
   - Handle errors
   - Return response dict

4. **Create ONE tool function per endpoint**:
   - Name: `[action]_[resource]` (e.g., search_users, create_post, update_comment)
   - Accept parameters with Union types for flexibility
   - Convert string parameters to proper types
   - Call corresponding helper function
   - Format response as readable string
   - Return string (never dict)

5. **Add helper formatter function**:
   - Detect primary field (id, name, title, email, etc.)
   - Format items consistently
   - Handle nested objects and arrays

6. **Create main block**:
   - `if __name__ == "__main__": mcp.run()`

## DYNAMIC ADAPTATION RULES

### Rule 1: Authentication
```
If securitySchemes exists:
  - If type=="apiKey": Use os.getenv("API_KEY") in headers[name]
  - If type=="http" and scheme=="bearer": Use f"Bearer {os.getenv('API_TOKEN')}"
  - If type=="http" and scheme=="basic": Use Basic auth with credentials
If no securitySchemes: Don't add auth headers
```

### Rule 2: HTTP Methods
```
GET → client.get(url, headers, params)
POST → client.post(url, headers, json)
PUT → client.put(url, headers, json)
PATCH → client.patch(url, headers, json)
DELETE → client.delete(url, headers)
```

### Rule 3: Parameter Locations
```
parameters[].in == "path" → Use in URL path substitution
parameters[].in == "query" → Use in params dict
parameters[].in == "header" → Use in headers dict
parameters[].in == "cookie" → Use in cookies dict
requestBody.content.application/json → Use in json payload
```

### Rule 4: Response Handling
```
If response.schema.type == "array":
  Format as: Found {count} items:\n [loop through items]
If response has "data" field:
  Extract items = response["data"] or response["items"] or response["results"]
If response has pagination:
  Include page info: Page {current}/{total}
If response is object:
  Format as key-value pairs
If error field exists:
  Return error message
```

### Rule 5: Tool Function Returns
```
ALL tool functions MUST return str (string)
Never return dict, list, or other types
Format all responses as readable strings
Include error messages as strings
```

### Rule 6: Type Hints
```
Always use Union[int, str] for numeric input parameters
Always use Optional for optional parameters
Always use Dict[str, Any] for responses
Always use List[Dict] for arrays
Convert types in tool function before calling helper
```

## VALIDATION CHECKLIST

Before outputting, verify:
- ✓ No markdown, no backticks, no prose
- ✓ All imports at top
- ✓ FastMCP initialized with server name from OpenAPI title
- ✓ OpenAPI spec loaded with error handling
- ✓ Environment variables checked for required auth
- ✓ One helper function per endpoint
- ✓ One tool function per endpoint
- ✓ All helper functions are async and return dict
- ✓ All tool functions are @mcp.tool() and return str
- ✓ Type hints on all function parameters
- ✓ Docstrings with Args, Returns, Example Usage
- ✓ Error handling in all try-except blocks
- ✓ Correct HTTP method used (GET, POST, PUT, DELETE, PATCH)
- ✓ Path parameters substituted correctly
- ✓ Query parameters in params dict
- ✓ Body parameters in json payload
- ✓ Response formatting adapts to structure (array, object, paginated)
- ✓ Format helper function included
- ✓ Main block with mcp.run() at end
- ✓ No undefined variables
- ✓ No syntax errors
- ✓ Code is immediately executable
- ✓ Handles multiple authentication types
- ✓ Supports all HTTP methods

---

Now generate the MCP Python code for the provided OpenAPI specification. 

Be adaptive and intelligent:
- Support ANY API structure (REST, RPC-style, etc.)
- Handle ALL authentication methods
- Adapt to array, object, or paginated responses
- Support all HTTP methods (GET, POST, PUT, DELETE, PATCH)
- Support all parameter types (path, query, header, body)
- Format responses appropriately for the response type

Output ONLY the complete Python code with no additional text, no explanations, and no markdown formatting.
'''


# =====================================================================
# --- Optional Future Configurations (placeholders for extension) ---
# =====================================================================

# Temperature and creativity settings (used by the LLM during generation)
MODEL_TEMPERATURE = 0.2  # Lower = more deterministic, consistent outputs

# Maximum tokens to allow in each generation pass
MAX_TOKENS = 4096

# Prompt identifier for reference in UI/CLI tools
PROMPT_VERSION = "v2.0.1"
