# lmdpro-mcp

Standards-compliant Model Context Protocol (MCP) JSON-RPC 2.0 server for LMDpro.

## Quickstart (`mcp.json`)

```json
{
  "mcpServers": {
    "lmdpro-elearning": {
      "command": "python3",
      "args": ["lmdpro-mcp/server.py"],
      "env": {
        "OPENROUTER_API_KEY": "${OPENROUTER_API_KEY}",
        "ODOO_URL": "https://lmdpro.odoo.com",
        "ODOO_API_KEY": "${ODOO_API_KEY}"
      }
    }
  }
}
```
