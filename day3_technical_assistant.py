import re
from pathlib import Path
import numpy as np

from openai import OpenAI, OpenAIError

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
print(f"Embedded {len(chunks)} chunks, {len(chunks[0]['embedding'])} dimensions each")

INSTRUCTIONS = """
You are a technical documentation assistant.

Rules:
- Answer technical questions clearly.
- Prefer Python examples.
- Explain complex concepts step by step.
- If you don't know something, say so.
"""


def answer(question, previous_response_id=None):
    """Retrieve matching chunks for the question and ask the model."""
    question_embedding = client.embeddings.create(
        model="text-embedding-3-small",  # must match the model used for the chunks
        input=question,
    ).data[0].embedding

    context = "\n\n".join(
        f"[Source: {chunk['source']}]\n[Section: {chunk['section']}]\n\n{chunk['text']}"
        for chunk in search(question_embedding, chunks)
    )

    return client.responses.create(
        model="gpt-5.2",
        instructions=INSTRUCTIONS,  # not carried over, so send it every time
        previous_response_id=previous_response_id,  # conversation state
        input=f"""<retrieved_context>
{context}
</retrieved_context>

<user_question>
{question}
</user_question>""",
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
        response = answer(question, previous_response_id)
    except OpenAIError as e:
        print(f"Request failed: {e}")
        continue

    previous_response_id = response.id
    print(f"\nAssistant: {response.output_text}")
