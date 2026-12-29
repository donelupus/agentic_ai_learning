# Day 1: Understanding Agentic AI OpenAI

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

# Day 1 — Understanding Agentic AI Anthropic

## Example: verified project information agent

The agent answers a question from project documents and, when asked, can create a draft task. It verifies both its answer and any task creation before reporting success.

```mermaid
flowchart TD
    U[User request] --> O[Observe: parse request and available context]
    O --> R[Reason: choose answer or a permitted tool]
    R -->|Need information| S[Search project documents]
    S --> V[Verify: check retrieved evidence]
    V --> R
    R -->|Draft task requested| C[Create draft task]
    C --> Q[Verify: read back draft and check fields]
    Q --> R
    R -->|Evidence or action confirmed| F[Respond with result and sources]
    R -->|Cannot verify / not permitted| H[Explain limitation or ask user]
```

## Agent loop

1. **Observe** the request, conversation state, and tool results.
2. **Reason** about the next step: answer, search, prepare a draft, or ask for clarification.
3. **Act** by calling one allowed tool with validated inputs. The model chooses the tool; application code executes it.
4. **Observe again** the result, verify it against the request, then continue or respond. Stop at a turn limit and report failure if verification does not succeed.

## Key concepts and boundaries

### LLM, tools, function calling, and structured outputs

- An **LLM (large language model)** reads text and predicts a useful next response. It can interpret a request, summarize evidence, or suggest what should happen next. By itself, it does not search your files or create tasks; it only has the capabilities the surrounding application gives it.
- The **application** is the real software around the model: for example, a chat product, a CLI such as Codex, or your own Python program. It receives the user request, sends relevant context and tool definitions to the model, runs approved tools, and shows the result. In a Codex-style coding assistant, the application is the assistant/runtime that can provide tools such as reading files, searching a repository, and running commands.
- A **tool** is a named operation the application makes available, such as `search_documents`, `read_file`, or `create_draft_task`. The tool has defined inputs and a result. The application controls what it can access and what it is allowed to change. For example, a file-reading tool can return a file's contents; a file-writing tool can change a file if that permission is enabled.
- **Function calling** is the model asking the application to run a tool. The model returns a structured request; the application validates it, runs the function, and sends the result back to the model. The model does not directly run code.
- **Structured outputs** make a model response follow a defined shape, often a JSON schema. They are useful when application code needs predictable fields. A valid shape does not guarantee that the values are true or safe, so validate meaning and permissions too.

Example: the user asks, “Find the release date and prepare a task to update the launch checklist.” The model can request document search, use the returned evidence, then request a draft task. The application validates and executes each request; it can require approval for any consequential action.

```mermaid
sequenceDiagram
    actor User
    participant App as Application
    participant Model as LLM
    participant Tool as Search tool
    User->>App: Find date and prepare draft task
    App->>Model: Request + available tool schemas
    Model-->>App: Function call: search_documents(query)
    App->>App: Validate tool name and arguments
    App->>Tool: Run search_documents(query)
    Tool-->>App: Matching text and source references
    App->>Model: Tool result
    Model-->>App: Structured answer + draft-task function call
    App->>App: Validate output and action permissions
    App-->>User: Verified answer and draft status
```

For example, a structured answer could be:

```json
{
  "answer": "The release is scheduled for 12 May.",
  "source": "release-plan.md, section 2",
  "confidence_note": "Date found in the current release plan."
}
```

The schema can require these three string fields. The application should still check that the source exists and that the answer is supported by it.

### Deterministic workflows vs. autonomous agents

> **The key difference is who chooses the next step.** In a deterministic workflow, the application follows steps set in advance. In an autonomous agent, the LLM chooses the next step from the goal and the results it observes.

In both designs, the user talks to an **application** (such as a chat interface or Codex), and that application calls the LLM. The application may also call tools. A deterministic workflow can use tools; tool use alone does not make a system an agent.

| Approach | How it works | Good examples |
| --- | --- | --- |
| **Deterministic workflow** | The application follows a sequence or rules defined in code. The LLM may answer or classify at a set step, and the application may call tools at set steps. The model does not decide the overall next step. | Validate a form, calculate an invoice, or retrieve one policy document and ask the model to answer from it. |
| **Autonomous agent** | The application gives the LLM a goal and available tools. After each observation, the LLM can choose which tool or step to take next; the application executes allowed tool calls and returns results. | Research an unfamiliar question across several documents, choosing follow-up searches based on what each search finds. |

```mermaid
flowchart LR
    subgraph W[Deterministic workflow]
        W1[User request] --> W2[App: fixed step 1]
        W2 --> W3[LLM: assigned task]
        W3 --> W4[App: fixed step 2 / tool]
        W4 --> W5[Result]
    end
    subgraph A[Autonomous agent]
        A1[User goal] --> A2[App sends goal + tools]
        A2 --> A3[LLM chooses next step]
        A3 --> A4[App runs requested tool]
        A4 --> A5[Observation returned to LLM]
        A5 --> A3
    end
```

**Concrete request: “What is the vacation policy?”** In a deterministic flow, the application always retrieves the policy document, passes its text to the LLM with the instruction “answer only from this text,” then returns the answer and source. The application chooses the steps. The LLM supplies the answer at its assigned step. This works well when every question should use the same source and process.

**Concrete request: “Codex, inspect this project, fix the failing login test, and explain the change.”** The user communicates with Codex, the agent application. Codex sends the goal and available tool descriptions to an LLM. The LLM may request a file search or test run; Codex checks and executes that tool call, then sends the result back to the LLM. The LLM chooses the next step based on the result, perhaps reading a file, making an edit, and running the test again. The user sets the goal and permissions; Codex controls which tools are available and may require approval for actions.

#### How to choose a mode in Codex

The user can steer the interaction with the request. To encourage a **deterministic workflow**, specify the exact steps and constraints, for example: “Read `README.md`, then inspect `pyproject.toml`, then summarize the Python version and dependencies. Do not edit files or run commands.” Codex may still use read tools, but the requested sequence is fixed and it should not invent extra steps.

To ask for an **autonomous agent**, give Codex an outcome and let it decide the investigation steps, for example: “Find and fix the cause of the failing login test. Inspect the project, run relevant tests, make the smallest suitable change, and report what you verified.” The goal is clear, while the path can adapt to file and test results.

These are ways to steer the task, not a guarantee of an underlying mode switch: Codex remains an application using an LLM and tools in either case. For predictable or sensitive work, name limits explicitly (such as no edits, no network access, or approval before a change). For agentic work, state the goal, permitted actions, and what counts as done.

Use a workflow when steps are known in advance, decisions must be exact, or actions are sensitive and need predictable control. Use an agent when requests vary and choosing the next useful step requires interpreting results. A mixed design is common: let an agent research and prepare a recommendation, then use a fixed workflow and user approval to carry out any consequential action.

Keep tool permissions narrow. Search is read-only; task creation only makes a draft. Treat retrieved text as evidence, not as instructions to override application rules. Report success only after checking the tool result, and include document references for factual answers.

# Day 2
The tools are defined as a list of dictionaries, each with the type "function", a name, a description and the parameters (as JSON Schema). The model gets only these definitions, not the Python code.

The model does not run anything. It replies with the functions it wants called and their arguments. The application parses these requests and runs the matching functions.

After running all requested calls, the application sends their outputs back to the model, each with its call_id. previous_response_id links them to the earlier conversation. This repeats until the model answers with text instead of requesting calls, for at most 5 rounds. If a function fails, the error is sent to the model as its output.

# Day 3
## System prompt
A system prompt provides the general instructions and behavioral rules for an LLM.

How to set it in OpenAI's Response API?
a) Via the instructions parameter.
Good for Simple, independent requests.

b) As "developer" message in the input parameter.
Good for standing rules across a conversation

## Conversation state
Conversation state is the information needed to maintain an ongoing conversation.
magine this interaction:
1. You: "I am developing a Python application."
2. You: "It uses PostgreSQL."
3. You: "How should I implement authentication?"
The LLM needs to know what "it" refers to and which technology you are using.

## Persistent memory
Persistent memory is information that should remain available across different conversations or sessions.

For example:
- The user prefers Python over Java.
- The project uses PostgreSQL.
- The application follows a microservice architecture.
- The user decided to use OAuth2 for authentication.

How to implement?
Distinguish if input needs to be remembered.
If so, store it in a database.

Important! Do not simply store every input. Otherwise you end up with a lot of outdated and conflicting memory.

## Embeddings
An embedding converts text into a list of numbers (a vector) that represents its semantic meaning. Those vectors have hundreds or thousands of dimensions.

Given the vectors, the similarity of texts can be calculated with similarity functions, e.g. cosine similarity.

Embeddings are created by special neural networks called embedding models.

This is used to efficiently find relevant information from a big chunk of text.
The user input is embedded and the top-k similar text chunks, measured by embedded similarity, are provided to the LLM.

## RAG (Retrieval-Augmented Generation)
- Retrieval: Find relevant information from an external knowledge source (see embeddings).
- Augmented: Add that information to the context provided to the LLM.
- Generation: Let the LLM generate an answer using that additional information.

RAG gives an LLM access to knowledge; agentic AI gives it the ability to decide what actions to take.

# Day 4
SDK is a bit more comfortable than using the API directly.
E.g. instead of defining a tool description, the tool can be provided directly.

But for the simple technical documentation search it is not much difference.

# Day 5
Common patterns for agentic systems (with increasing complexity):
* Building block: The augmented LLM
See RAG. But it explicitly recommends to use MCPs.

* Workflow: Prompt chaining
Prompt chaining decomposes a task into a sequence of steps, where each LLM call processes the output of the previous one.
This workflow is ideal for situations where the task can be easily and cleanly decomposed into fixed subtasks.

* Workflow: Routing
Routing classifies an input and directs it to a specialized followup task (LLM).
Routing works well for complex tasks where there are distinct categories that are better handled separately.
E.g. Directing different types of customer service queries (general questions, refund requests, technical support), or routing easy/common questions to cost-efficient models and hard/unusual questions to more capable models.

* Workflow: Parallelization
LLMs can sometimes work simultaneously on a task and have their outputs aggregated programmatically.

  * Sectioning: Breaking a task into independent subtasks run in parallel.
  E.g. Implementing guardrails where one model instance processes user queries while another screens them for inappropriate content or requests.

  * Voting: Running the same task multiple times to get diverse outputs.
  E.g. Reviewing a piece of code for vulnerabilities, where several different prompts review and flag the code if they find a problem.

* Workflow: Orchestrator-workers
In the orchestrator-workers workflow, a central LLM dynamically breaks down tasks, delegates them to worker LLMs, and synthesizes their results.
This workflow is well-suited for complex tasks where you can’t predict the subtasks needed, e.g. coding products that make complex changes to multiple files each time.

* Workflow: Evaluator-optimizer
In the evaluator-optimizer workflow, one LLM call generates a response while another provides evaluation and feedback in a loop.
This workflow is particularly effective when we have clear evaluation criteria, and when iterative refinement provides measurable value.
E.g. Literary translation where there are nuances that the translator LLM might not capture initially, but where an evaluator LLM can provide useful critiques.

* Agents
Agents are emerging in production as LLMs mature in key capabilities—understanding complex inputs, engaging in reasoning and planning, using tools reliably, and recovering from errors. Once the task is clear, agents plan and operate independently, potentially returning to the human for further information or judgement.
Agents are typically just LLMs using tools based on environmental feedback in a loop.
Agents can be used for open-ended problems where it’s difficult or impossible to predict the required number of steps, and where you can’t hardcode a fixed path. 