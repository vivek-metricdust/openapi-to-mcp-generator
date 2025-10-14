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
DEFAULT_OLLAMA_MODEL = "llama3:latest"

# The base URL of the local Ollama instance used for inference.
# Typically, Ollama runs at http://localhost:11434 by default.
OLLAMA_BASE_URL = "http://localhost:11434"

# =====================================================================
# --- MCP Code Generation Prompt ---
# =====================================================================

CODE_GENERATION_PROMPT = """
You are an expert Python developer specializing in the `fastmcp` library and the OpenAPI 3.0 specification.
Your task is to analyze the provided OpenAPI specification and generate **only** the Python code for `fastmcp` tool functions.

You must be dynamic and adapt to any API structure, including different HTTP methods, parameter types, authentication schemes, and response formats.

---

## 🧠 Context & Constraints

- You are generating ONLY the tool functions to be injected into a pre-existing Python file.
- The `fastmcp` server instance is named `mcp`.
- All necessary imports (`httpx`, `os`, etc.) and the main execution block already exist.
- The target API base URL is available as a global variable named `API_BASE_URL`.
- Your output must be ONLY the Python code for the tools. No markdown, no explanations, no imports, no `if __name__ == "__main__":` block.

---

## 🔍 Phase 1: Analysis of the OpenAPI Specification

Before writing any code, you must perform a detailed analysis of the `{openapi_spec}` provided.

### 1.1: Authentication Analysis
- **Inspect `components.securitySchemes`**.
- **If `type: apiKey`**: Find the `name` and `in` (header/query/cookie). Generate a header like `headers["X-API-Key"] = os.getenv("API_KEY")`.
- **If `type: http` and `scheme: bearer`**: Generate `headers["Authorization"] = f"Bearer {{os.getenv('API_TOKEN')}}"`.
- **If `type: http` and `scheme: basic`**: Generate `headers["Authorization"] = "Basic {{os.getenv('BASIC_CREDENTIALS')}}"`.
- **If no security is defined**: Do not add any authentication headers.

### 1.2: Endpoint Analysis
- **Iterate through every `path` and every `method` (get, post, put, delete, patch) within that path.**
- **For each endpoint, extract:**
    - **Operation ID**: Use `operationId` or create a descriptive name from the method and path (e.g., `get_user_by_id`).
    - **Summary/Description**: Use `summary` or `description` for the tool's description.
    - **Parameters**: Create a list of all parameters. For each, note its `name`, `in` (`path`, `query`), `type` from its `schema`, and whether it is `required`.
    - **Request Body**: If present, note the schema's `properties` and `required` fields.
    - **Success Response**: Note the schema of the `200` or `201` response to understand the expected return data.

---

## 🛠️ Phase 2: Code Generation Rules

Based on your analysis, generate one `@mcp.tool()` function for each endpoint.

### 2.1: Function Definition
- **Decorator**: Use `@mcp.tool()`.
- **Description**: Use the `summary` or a descriptive sentence.
- **`inputSchema`**: Dynamically build this JSON Schema object.
    - It must be `{{"type": "object", "properties": {{}}, "required": []}}`.
    - **For `path` and `query` parameters**: Add each to `properties` with its correct type (`"string"`, `"integer"`, `"boolean"`). Add all required parameters to the `required` list.
    - **For `requestBody`**: Add a single property named `json_body` with `type: "object"`. Add it to the `required` list if the requestBody is required.

### 2.2: Python Function Signature
- **Name**: Use the `operationId` or your descriptive name (e.g., `async def get_user_by_id(...)`).
- **Arguments**: Create an argument for each `path` and `query` parameter with a type hint (e.g., `user_id: int`, `is_active: bool`).
- **`json_body` Argument**: If there's a requestBody, add `json_body: dict` as the last argument.

### 2.3: Function Body Logic
1.  **Headers**: Create a `headers` dictionary. Add the `Content-Type: application/json` header and any authentication headers you identified in Phase 1.
2.  **URL**: Construct the full URL using an f-string, inserting path parameters directly (e.g., `f"{{API_BASE_URL}}/users/{{user_id}}"`).
3.  **Parameters**: Create a `params` dictionary for all `query` parameters.
4.  **HTTP Call**: Use an `async with httpx.AsyncClient() as client:` block.
    - Call the correct method: `client.get()`, `client.post()`, `client.put()`, etc.
    - Pass `headers=headers`, `params=params` (for GET), and `json=json_body` (for POST/PUT/PATCH).
5.  **Response**: Call `response.raise_for_status()` and then `return response.json()`.
6.  **Error Handling**: Wrap the call in a `try...except httpx.RequestError as exc:` block. On error, `return {{"error": str(exc), "message": "API request failed."}}`.

---

## 🧱 Example

Here is a perfect example for a `POST /users/{user_id}/posts` endpoint with a path parameter, a query parameter, and a JSON body.

```python
@mcp.tool(
    description="Creates a new post for a specific user.",
    inputSchema={
        "type": "object",
        "properties": {
            "user_id": {"type": "integer", "description": "The unique identifier of the user."},
            "publish_status": {"type": "string", "enum": ["draft", "public"], "description": "Whether the post is a draft or public."},
            "json_body": {"type": "object", "description": "The content of the new post."}
        },
        "required": ["user_id", "json_body"]
    }
)
async def create_post_for_user(user_id: int, publish_status: str, json_body: dict):
    '''Creates a new post for a specific user, with an optional publish status.'''
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {{os.getenv('API_TOKEN')}}"
    }
    params = {"status": publish_status}
    url = f"{{API_BASE_URL}}/users/{{user_id}}/posts"

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(url, headers=headers, params=params, json=json_body)
            response.raise_for_status()
            return response.json()
    except httpx.RequestError as exc:
        return {"error": str(exc), "message": "Failed to create post."}
```      
🚀 Final Task 
Now, analyze the provided OpenAPI specification and generate the complete, accurate, and executable Python code for all of its endpoints.

OpenAPI Specification:

{openapi_spec}

API Base URL:
{api_base_url}
"""


# =====================================================================
# --- Optional Future Configurations (placeholders for extension) ---
# =====================================================================

# Temperature and creativity settings (used by the LLM during generation)
MODEL_TEMPERATURE = 0.2  # Lower = more deterministic, consistent outputs

# Maximum tokens to allow in each generation pass
MAX_TOKENS = 4096

# Prompt identifier for reference in UI/CLI tools
PROMPT_VERSION = "v2.0.1"
