import uuid
import chromadb

# Initialize in-memory ChromaDB client
chroma_client = chromadb.Client()


def chunk_text(text: str, chunk_size: int = 450, overlap: int = 80) -> list[str]:
    """Splits resume text into overlapping word chunks for semantic retrieval."""
    words = text.split()
    if not words:
        return []

    chunks = []
    step = max(1, chunk_size - overlap)
    for i in range(0, len(words), step):
        chunk = " ".join(words[i : i + chunk_size])
        if chunk.strip():
            chunks.append(chunk)
    return chunks


def retrieve_relevant_resume_sections(
    resume_text: str, job_description: str, top_k: int = 5
) -> str:
    """Indexes resume chunks into a temporary ChromaDB collection and retrieves top matches."""
    chunks = chunk_text(resume_text)
    if not chunks:
        return resume_text[:3000]

    collection_name = f"resume_{uuid.uuid4().hex}"
    collection = chroma_client.create_collection(name=collection_name)

    try:
        ids = [f"chunk_{i}" for i in range(len(chunks))]
        collection.add(documents=chunks, ids=ids)

        results = collection.query(
            query_texts=[job_description],
            n_results=min(top_k, len(chunks)),
        )
        matched_docs = results.get("documents", [[]])[0]
        return "\n\n".join(matched_docs) if matched_docs else resume_text[:3000]
    finally:
        # Clean up temporary collection to keep Render RAM usage low
        try:
            chroma_client.delete_collection(name=collection_name)
        except Exception:
            pass