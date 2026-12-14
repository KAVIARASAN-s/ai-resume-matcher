import os
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel

# 1. .env file-la irundhu GEMINI_API_KEY load panrom
load_dotenv()

# 2. AI kitta irundhu enna format-la output venum nu Blueprint (Schema) podrom
class ResumeMatchResult(BaseModel):
    match_score: int
    missing_skills: list[str]
    interview_questions: list[str]

# 3. Gemini Client start panrom
client = genai.Client()

# 4. Dummy Resume & JD vachu test panrom
prompt = """
Analyze this Resume against the Job Description:
Resume: Fresher with skills in Python, SQL, Pandas, and Machine Learning basics.
Job Description: Looking for an Applied AI Engineer with Python, FastAPI, RAG, and Docker skills.
"""

response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents=prompt,
    config=types.GenerateContentConfig(
        response_mime_type="application/json",
        response_schema=ResumeMatchResult,
    ),
)

print(response.text)