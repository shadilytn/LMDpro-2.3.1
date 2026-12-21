# lmdpro-sdk

Typed Python SDK supporting local embedded mode, remote REST API mode, and Odoo 19 JSON-2 sync.

```python
from client import LMDproClient

sdk = LMDproClient()
pkg = sdk.automate("# Autonomous AI Agents\nExplain MCP and Least Agency.", major="AI & Data Science")
print(pkg["qa_audit"])
```
