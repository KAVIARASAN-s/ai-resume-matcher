import io
import json
from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pypdf import PdfReader
from google import genai
from google.genai import types
from pydantic import BaseModel

from backend.rag_engine import retrieve_relevant_chunks

# 1. .env file-la irundhu API key load panrom
load_dotenv()

app = FastAPI(title="AI Resume & Job Match Assistant")

# 2. CORS permission setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# 3. Gemini Client & Structured Output Schema
client = genai.Client()

class ResumeMatchResult(BaseModel):
    match_score: int
    missing_skills: list[str]
    interview_questions: list[str]

# 4. Frontend HTML & JS files-ai serve panra routes
@app.get("/")
def serve_home():
    return FileResponse("frontend/index.html")

@app.get("/script.js")
def serve_script():
    return FileResponse("frontend/script.js")

@app.get("/health")
def health_check():
    return {"status": "ok", "message": "AI Resume Matcher API is live!"}

# 5. Main AI Endpoint: PDF Resume + Job Description -> JSON Analysis
@app.post("/analyze-resume")
async def analyze_resume(
    resume_file: UploadFile = File(...),
    job_description: str = Form(...)
):
    if not resume_file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Please upload a valid PDF file.")

    pdf_bytes = await resume_file.read()
    reader = PdfReader(io.BytesIO(pdf_bytes))
    resume_text = ""
    for page in reader.pages:
        text = page.extract_text()
        if text:
            resume_text += text + "\n"

    if not resume_text.strip():
        raise HTTPException(status_code=400, detail="Could not extract text from this PDF.")

    relevant_chunks = retrieve_relevant_chunks(resume_text, job_description, top_k=4)
    context_text = "\n---\n".join(relevant_chunks)

    prompt = f"""
    You are an expert Technical Recruiter and Senior AI Engineer.
    Compare the candidate's relevant resume sections with the Job Description below.

    Relevant Resume Sections:
    {context_text}

    Job Description:
    {job_description}

    Provide:
    1. match_score: An honest ATS compatibility percentage (0 to 100).
    2. missing_skills: Important skills/tools mentioned in the JD that are missing or weak in the resume.
    3. interview_questions: 4 targeted technical interview questions based on the candidate's actual background and the JD gaps.
    """

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ResumeMatchResult,
        ),
    )

    return json.loads(response.text)