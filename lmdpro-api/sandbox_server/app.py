"""Dedicated Isolated Sandbox Microservice (runs in locked-down container)."""

from __future__ import annotations

import os
from typing import Any, Dict, Optional

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from lmdpro_engine.sandbox import execute_python_sandboxed, sandbox_status

app = FastAPI(
    title="LMDpro Isolated Sandbox Server",
    version="1.0.0",
    description="Locked-down Python execution microservice for LMDpro interactive labs.",
)


class ExecuteRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=16_384)
    timeout_sec: float = Field(5.0, ge=0.5, le=15.0)
    memory_mb: int = Field(128, ge=32, le=512)


def _check_auth(authorization: Optional[str]) -> None:
    expected = os.getenv("SANDBOX_TOKEN", "")
    if not expected:
        return
    if authorization != f"Bearer {expected}":
        raise HTTPException(status_code=401, detail="Invalid or missing sandbox bearer token.")


@app.get("/health")
def health() -> Dict[str, Any]:
    return {"status": "ok", "service": "lmdpro-sandbox-server"}


@app.get("/policy")
def policy() -> Dict[str, Any]:
    return sandbox_status()


@app.post("/execute")
def execute(req: ExecuteRequest, authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    _check_auth(authorization)
    return execute_python_sandboxed(
        code=req.code,
        timeout_sec=req.timeout_sec,
        memory_mb=req.memory_mb,
    )
