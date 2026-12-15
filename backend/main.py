import io
import os
import time
from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from google import genai
from google.genai import types
from pydantic import BaseModel
from pypdf import PdfReader

from backend.rag_engine import retrieve_relevant_resume_sections

# Load environment variables (.env locally, Environment Variables on Render)
load_dotenv()

app = FastAPI(title="AI Resume & Job Match Assistant")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Gemini SDK client (uses GEMINI_API_KEY automatically)
client = genai.Client()


class InterviewQA(BaseModel):
    question: str
    answer: str


class MatchResult(BaseModel):
    match_score: int
    missing_skills: list[str]
    interview_qa: list[InterviewQA]


def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """Extracts plain text from all pages of an uploaded PDF file."""
    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        pages_text = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                pages_text.append(text)
        return "\n".join(pages_text).strip()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not read PDF file: {str(e)}")


def generate_with_fallback(prompt: str):
    """Calls active Gemini 3.5 models with smart retry and fallback on 503/429/404."""
    attempts_plan = [
        ("gemini-3.5-flash-lite", 2.0),
        ("gemini-3.5-flash", 2.5),
        ("gemini-3.5-flash-lite", 4.0),
    ]

    last_error = ""
    for model_name, wait_seconds in attempts_plan:
        try:
            return client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=MatchResult,
                    temperature=0.4,
                ),
            )
        except Exception as e:
            last_error = str(e)
            if any(code in last_error for code in ["503", "UNAVAILABLE", "429", "404", "NOT_FOUND"]):
                time.sleep(wait_seconds)
                continue
            raise HTTPException(status_code=500, detail=f"Gemini API Error: {last_error}")

    raise HTTPException(
        status_code=503,
        detail="Gemini servers are experiencing temporary high demand. Please wait 10 seconds and click Analyze again.",
    )


@app.get("/")
def serve_home():
    return FileResponse("frontend/index.html")


@app.get("/script.js")
def serve_script():
    return FileResponse("frontend/script.js")


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/analyze-resume", response_model=MatchResult)
async def analyze_resume(
    resume_file: UploadFile = File(...),
    job_description: str = Form(...),
):
    if not resume_file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    if not job_description.strip():
        raise HTTPException(status_code=400, detail="Job description cannot be empty.")

    pdf_bytes = await resume_file.read()
    resume_text = extract_text_from_pdf(pdf_bytes)

    if not resume_text:
        raise HTTPException(
            status_code=400,
            detail="No readable text found in this PDF. Please upload a text-based PDF (not a scanned image).",
        )

    # Retrieve top matching resume sections using ChromaDB RAG
    relevant_context = retrieve_relevant_resume_sections(resume_text, job_description)

    prompt = f"""
You are an expert Technical Recruiter and Hiring Manager.
Compare the candidate's retrieved resume evidence against the target Job Description.

Target Job Description:
{job_description}

Retrieved Candidate Resume Evidence:
{relevant_context}

Provide a structured JSON response with:
1. match_score: An ATS compatibility integer score from 0 to 100 based on skill, tool, and experience alignment.
2. missing_skills: A concise list of important skills, tools, or requirements from the Job Description that are missing or weak in the resume.
3. interview_qa: Exactly 5 targeted technical and scenario-based interview questions tailored specifically to the Job Description and candidate profile. For each question, provide a clear, strong, interview-ready answer (3 to 4 sentences) that demonstrates practical understanding and connects well to the role.
"""

    response = generate_with_fallback(prompt)

    if not response or not response.text:
        raise HTTPException(status_code=500, detail="Empty response received from AI model.")

    return MatchResult.model_validate_json(response.text)