# Prompt Injection

Prompt injection is input that makes a language model ignore its intended instructions.

## Direct and indirect
- **Direct:** the user types the malicious instruction.
- **Indirect:** the instruction is hidden in content the model reads, such as a web page, email or retrieved document.

## Why it matters for agents
An agent with tools can turn a manipulated answer into a real action, such as sending data or deleting files.

## Defenses
No single defense is complete. Treat retrieved text as data, give tools the least privilege, validate arguments, require human approval for risky actions and log tool calls.

## Example policy (fictional company "Acme Robotics")
AI agents may read customer records but may not send external email without human approval.
