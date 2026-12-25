# Day 1: Understanding Agentic AI

## 1. Concepts

**AI agent:** a program in which an LLM, given a goal, decides which actions to take, uses tools to take them, and adapts to the results until it reaches the goal or a limit.

| Term | Role |
|---|---|
| LLM | Reasons and chooses the next step; acts on nothing by itself |
| Tool | A function the application offers, e.g. search or create a ticket |
| Function calling | The LLM *requests* a tool with arguments; the application validates and runs it |
| Structured output | A reply that follows a schema (e.g. JSON), so code can process it reliably |

## 2. The agent loop

**Observe → Reason → Act → Observe**

1. **Observe:** read the goal and what is known so far.
2. **Reason:** choose the next step: call a tool, ask the user, or finish.
3. **Act:** the application runs the requested tool.
4. **Observe:** feed the result or error back to the LLM and repeat.

The loop ends when success is verified, a human is needed, or a limit (steps, time, cost) is hit.

## 3. Workflow or agent?

| | Deterministic workflow | Autonomous agent |
|---|---|---|
| Next step chosen by | Code | LLM, at runtime |
| Strengths | Predictable, testable, cheap | Handles open-ended, varying tasks |
| Weaknesses | Rigid | Slower, costlier, harder to test |

**Do not use an agent** when the steps are known in advance, when plain code or a single LLM call is enough, or when errors are costly and the result cannot be checked or approved.

## 4. Exercise: low-stock reorder agent

**Task:** "Reorder item X if its stock is low."

| Step | Tool | Type |
|---|---|---|
| Retrieve | `get_stock(item_id)`, `get_open_orders(item_id)` | Read |
| Act | `create_order(item_id, quantity, request_id)` | Write |
| Verify | `get_order(order_id)` | Read |

```mermaid
flowchart TD
    U([User goal]) --> L[LLM: choose next step]
    L -->|tool request| G{Guardrails:<br/>valid, allowed, within limits?}
    G -->|no: return reason| L
    G -->|read| R[get_stock / get_open_orders / get_order]
    G -->|write| H{Human approves?}
    H -->|yes| W[create_order]
    H -->|no| L
    R -->|observation| L
    W -->|result or error| L
    L -->|finish| V{Code check: required order<br/>exists and matches,<br/>or none is needed?}
    V -->|yes| D([Report result])
    V -->|no| E([Escalate to human])
    G -->|limit reached| E
```

### Safeguards

- **Verify independently:** read the order back; a "success" message from the write is not proof.
- **No duplicates:** check open orders first and reuse the same `request_id` on retries.
- **Approval:** a human confirms every order before it is created.
- **Limits:** e.g. at most 8 steps and a maximum order quantity, enforced in code.

### Design note

With a fixed stock threshold and order quantity, this task should be a **workflow**, not an agent. An agent pays off only if the steps vary, e.g. comparing suppliers or handling delivery problems described in free text.

## 5. Takeaway

The LLM proposes; the application validates, executes and verifies.
