AGENT TOKEN MVP — REAL PRODUCT DEMO

WHAT THIS IS
This system proves that AI agents can pass a small token instead of full context,
and the receiving agent can reconstruct the task locally and execute it using an LLM.

CORE IDEA
Do NOT send full prompt context between systems.
Send a signed token that resolves to local data.

FLOW
1. Agent A creates token
2. Token is transmitted
3. Agent B validates token
4. Agent B resolves context from vault
5. Agent B executes task with LLM

WHY THIS MATTERS
- Reduces payload size
- Can reduce latency
- Enables secure handoff
- Supports repeatable workflows
- Useful for multi-agent systems

WHAT WAS PROVEN
- Token replaces context
- Replay attacks are blocked
- Permission control enforced
- Multiple task types supported
- Real LLM execution works
- Larger contexts show materially better savings

FILES
- app.py → API + logic
- vault.json → local context store
- sdk.py → simple client wrapper
- .env → API key
- requirements.txt → dependencies
- README.txt → project summary

ENDPOINTS
- /agent-a/create-token
- /agent-b/consume-token
- /baseline/full-context

SDK USAGE
from sdk import TokenAgentClient

client = TokenAgentClient()
result = client.run_task(
    task_id="TASK-001",
    role="RESEARCH",
    user_goal="Summarize Q1 and give top risks"
)

print(result)

RESULTS SO FAR
Small context test:
- Full context: 444 chars
- Token: 301 chars
- Saved: 143 chars

Large context test:
- Full context: 1688 chars
- Token: ~300 chars
- Saved: ~1380 chars
- Roughly ~80% payload reduction

CONCLUSION
This MVP demonstrates a valid architecture for token-based AI agent communication.

NEXT STEPS
- Add Redis for nonce store
- Add vector DB for dynamic context
- Add auth layer
- Add usage logging
- Add packaging and deploy
