import json
import time
import hmac
import hashlib
import secrets
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

app = FastAPI(title="Agent Token MVP")

SECRET_KEY = b"dev-secret-change-me"
VAULT_PATH = Path("vault.json")
USED_NONCES = set()

class TokenRequest(BaseModel):
    user_goal: str
    task_id: str
    role: str

class TokenPayload(BaseModel):
    token_id: str
    taxonomy_path: str
    nonce: str
    version: str
    permission_tag: str
    issued_at: int
    expires_at: int
    user_goal: str
    signature: str

class SpecialistInput(BaseModel):
    token_id: str
    taxonomy_path: str
    system_prompt: str
    input_text: str
    output_format: str
    user_goal: str

class BaselineRequest(BaseModel):
    user_goal: str
    full_context: str

def load_vault():
    return json.loads(VAULT_PATH.read_text())

def sign(data: str) -> str:
    return hmac.new(SECRET_KEY, data.encode(), hashlib.sha256).hexdigest()

def compute_string(token: TokenPayload) -> str:
    return f"{token.token_id}|{token.taxonomy_path}|{token.nonce}|{token.version}|{token.permission_tag}|{token.issued_at}|{token.expires_at}|{token.user_goal}"

def make_token(task_id: str, role: str, user_goal: str) -> TokenPayload:
    vault = load_vault()

    if task_id not in vault:
        raise HTTPException(404, "Task not found")

    entry = vault[task_id]
    issued = int(time.time())
    expires = issued + 300

    token = TokenPayload(
        token_id=task_id,
        taxonomy_path=entry["task_type"],
        nonce=secrets.token_hex(8),
        version="1.0",
        permission_tag=role,
        issued_at=issued,
        expires_at=expires,
        user_goal=user_goal,
        signature=""
    )

    token.signature = sign(compute_string(token))
    return token

def validate_token(token: TokenPayload):
    expected = sign(compute_string(token))

    if not hmac.compare_digest(expected, token.signature):
        raise HTTPException(400, "Invalid signature")

    if token.nonce in USED_NONCES:
        raise HTTPException(400, "Replay detected")

    if int(time.time()) > token.expires_at:
        raise HTTPException(400, "Expired token")

def resolve_token(token: TokenPayload) -> SpecialistInput:
    vault = load_vault()

    if token.token_id not in vault:
        raise HTTPException(404, "Not found")

    entry = vault[token.token_id]

    if entry["allowed_role"] != token.permission_tag:
        raise HTTPException(403, "Permission denied")

    USED_NONCES.add(token.nonce)

    return SpecialistInput(
        token_id=token.token_id,
        taxonomy_path=entry["task_type"],
        system_prompt=entry["system_prompt"],
        input_text=entry["input_text"],
        output_format=entry["output_format"],
        user_goal=token.user_goal
    )

def run_specialist(payload: SpecialistInput):
    prompt = f"""
System: {payload.system_prompt}

User goal: {payload.user_goal}

Text:
{payload.input_text}

Output format:
{payload.output_format}
"""

    response = client.responses.create(
        model="gpt-4.1-mini",
        input=prompt
    )

    return {
        "model_output": response.output[0].content[0].text
    }

@app.post("/baseline/full-context")
def baseline(req: BaselineRequest):
    start = time.perf_counter()

    prompt = f"""
System: You are a specialist assistant.

User goal: {req.user_goal}

Text:
{req.full_context}
"""

    response = client.responses.create(
        model="gpt-4.1-mini",
        input=prompt
    )

    elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
    approx_chars_sent = len(req.user_goal) + len(req.full_context)

    return {
        "mode": "full_context",
        "approx_chars_sent": approx_chars_sent,
        "latency_ms": elapsed_ms,
        "result": {
            "model_output": response.output[0].content[0].text
        }
    }

@app.post("/agent-a/create-token")
def create(req: TokenRequest):
    token = make_token(req.task_id, req.role, req.user_goal)

    compact_token = json.dumps(token.model_dump(), separators=(",", ":"))

    return {
        "token": token.model_dump(),
        "approx_chars_sent": len(compact_token)
    }

@app.post("/agent-b/consume-token")
def consume(token: TokenPayload):
    start = time.perf_counter()

    validate_token(token)
    resolved = resolve_token(token)
    result = run_specialist(resolved)

    elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
    compact_token = json.dumps(token.model_dump(), separators=(",", ":"))
    full_context_size = len(resolved.user_goal) + len(resolved.input_text)

    return {
        "mode": "token_handoff",
        "token_chars_received": len(compact_token),
        "equivalent_full_context_chars": full_context_size,
        "chars_saved": full_context_size - len(compact_token),
        "latency_ms": elapsed_ms,
        "result": result
    }

@app.get("/health")
def health():
    return {"status": "ok"}
