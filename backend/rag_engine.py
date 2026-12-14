from pypdf import PdfReader
import chromadb

# 1. PDF-la irundhu full text extract panra function
def extract_text_from_pdf(pdf_path: str) -> str:
    reader = PdfReader(pdf_path)
    full_text = ""
    for page in reader.pages:
        text = page.extract_text()
        if text:
            full_text += text + "\n"
    return full_text.strip()

# 2. Periya text-ai chinna chunks-aa pirikkira function
def chunk_text(text: str, chunk_size: int = 300, overlap: int = 50) -> list[str]:
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += chunk_size - overlap
    return chunks

# 3. ChromaDB-la store panni, JD-ku match aagura top chunks-ai edukkurom
def retrieve_relevant_chunks(resume_text: str, job_description: str, top_k: int = 3) -> list[str]:
    chunks = chunk_text(resume_text)
    if not chunks:
        return []

    # In-memory ChromaDB client start panrom
    chroma_client = chromadb.Client()
    collection = chroma_client.get_or_create_collection(name="resume_chunks")

    # Ovvoru chunk-ukkum unique ID kuduthu DB-la add panrom
    ids = [f"chunk_{i}" for i in range(len(chunks))]
    collection.add(documents=chunks, ids=ids)

    # Job Description vachu semantic search panrom
    n_results = min(top_k, len(chunks))
    results = collection.query(
        query_texts=[job_description],
        n_results=n_results
    )

    # Clean up collection for next request
    chroma_client.delete_collection(name="resume_chunks")

    return results["documents"][0]

# Test run block
if __name__ == "__main__":
    sample_text = extract_text_from_pdf("sample_resume.pdf")
    print(f"Total extracted characters: {len(sample_text)}\n")

    test_jd = "Looking for a Data Scientist and AI Engineer with Python, SQL, Machine Learning, and FastAPI experience."
    matched_chunks = retrieve_relevant_chunks(sample_text, test_jd)

    print("--- Top Matched Resume Chunks ---")
    for idx, chunk in enumerate(matched_chunks, 1):
        print(f"\n[Match {idx}]: {chunk}")