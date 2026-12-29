import anthropic
from dotenv import load_dotenv
import json
from pathlib import Path
import re
import numpy as np

from openai import OpenAI

load_dotenv()

agent = anthropic.Anthropic()

DOCS_DIR = Path(__file__).parent / "resources" / "day3_technical_assistant"


def chunk_documents(docs_dir=DOCS_DIR, max_chars=1000):
    """Split all Markdown files into one chunk per "##" section.

    Sections longer than max_chars are split further between paragraphs
    (a single longer paragraph stays whole).
    """
    chunks = []
    for path in sorted(Path(docs_dir).glob("*.md")):
        text = path.read_text(encoding="utf-8")
        title = text.partition("\n")[0].lstrip("# ").strip()

        for section in re.split(r"(?m)^(?=## )", text):
            # Drop the "# Title" line; the title is added to every chunk below
            body = re.sub(r"(?m)\A# .*\n", "", section).strip()
            if not body:
                continue

            parts = [""]
            for paragraph in body.split("\n\n"):
                if parts[-1] and len(parts[-1]) + len(paragraph) + 2 > max_chars:
                    parts.append("")
                parts[-1] = f"{parts[-1]}\n\n{paragraph}".strip()

            # Text before the first "##" heading belongs to the title
            heading = body.partition("\n")[0]
            name = heading[3:].strip() if heading.startswith("## ") else title

            for part in parts:
                chunks.append({
                    "source": path.name,
                    "section": name,
                    "text": f"{title}\n\n{part}",
                })
    return chunks


def embed_chunks(client, chunks, model="text-embedding-3-small"):
    """Add an "embedding" vector to every chunk, using one API request."""
    if not chunks:
        raise ValueError("No chunks to embed; check the documents folder")

    response = client.embeddings.create(
        model=model,
        input=[chunk["text"] for chunk in chunks],
    )
    # item.index is the position of the text in the input list
    for item in response.data:
        chunks[item.index]["embedding"] = item.embedding
    return chunks

def search(query_embedding, chunks, top_k=4):
    """Return the top_k chunks most similar to the query, best first."""
    # OpenAI embeddings have length 1, so the dot product is the cosine similarity
    return sorted(
        chunks,
        key=lambda chunk: np.dot(query_embedding, chunk["embedding"]),
        reverse=True,
    )[:top_k]

client = OpenAI()

chunks = embed_chunks(client, chunk_documents())

def search_documentation(query: str) -> str:
    """Search the technical documentation.

    Args:
        query: A standalone question or search phrase.
    """
    query_embedding = client.embeddings.create(
        model="text-embedding-3-small",  # must match the model used for the chunks
        input=query,
    ).data[0].embedding

    return "\n\n".join(
        f"[Source: {chunk['source']}]\n[Section: {chunk['section']}]\n\n{chunk['text']}"
        for chunk in search(query_embedding, chunks)
    )


tools = [
    {
        "name": "search_documentation",
        "description": (
            "Search the technical documentation. "
            "Use this when the user asks questions "
            "about the application's technical setup."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query"
                }
            },
            "required": ["query"],
            "additionalProperties": False
        }
    }
]

SYSTEM_PROMPT = """
You are a technical documentation assistant.

Use the search_documentation tool when questions
relate to the technical documentation.

Base technical answers on retrieved documents.
If the documentation doesn't contain the answer,
say so explicitly.
"""

tool_handlers = {
    "search_documentation": search_documentation
}


def run_agent(question: str):

    messages = [
        {"role": "user", "content": question}
    ]

    for _ in range(5):  # Safety limit

        response = agent.messages.create(
            model="claude-sonnet-5-6",
            max_tokens=2048,
            system=SYSTEM_PROMPT,
            tools=tools,
            messages=messages
        )

        # Add Claude's response to conversation history
        messages.append({
            "role": "assistant",
            "content": response.content
        })

        # Claude has finished its turn
        if response.stop_reason != "tool_use":
            break

        # Execute requested tools
        tool_results = []

        for block in response.content:

            if block.type != "tool_use":
                continue

            try:
                handler = tool_handlers[block.name]
                result = handler(**block.input)

                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": json.dumps(result)
                })

            except Exception as error:
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": str(error),
                    "is_error": True
                })

        # Send tool results back to Claude
        messages.append({
            "role": "user",
            "content": tool_results
        })

    else:
        raise RuntimeError("Agent exceeded maximum tool iterations")

    return "\n".join(
        block.text
        for block in response.content
        if block.type == "text"
    )


print("Ask a question, or type 'exit' to quit.")
previous_response_id = None

while True:
    try:
        question = input("\nYou: ").strip()
    except (EOFError, KeyboardInterrupt):  # Ctrl-D or Ctrl-C
        print()
        break

    if question.lower() in ("exit", "quit"):
        break
    if not question:
        continue

    try:
        response = run_agent(question)
    except anthropic.APIStatusError as error:
        print(f"Status issue: {error}")
        continue
    except anthropic.APIConnectionError:
        print(f"Connection failed")
        continue

    print(f"\nAssistant: {response}")
