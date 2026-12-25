# Day 1 — Understanding Agentic AI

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
