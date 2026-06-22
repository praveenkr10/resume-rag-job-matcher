from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.rag_engine import analyze_resume_against_job

app = FastAPI(
    title="Resume RAG Job Matcher",
    description="A RAG-style AI application that compares resumes against job descriptions and provides match analysis.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {
        "message": "Resume RAG Job Matcher API",
        "status": "running",
    }


@app.get("/health")
def health_check():
    return {
        "status": "OK",
        "service": "Resume RAG Job Matcher",
    }


@app.post("/api/analyze")
async def analyze_resume(
    resume_file: UploadFile = File(...),
    job_description: str = Form(...),
):
    if not job_description or len(job_description.strip()) < 50:
        raise HTTPException(
            status_code=400,
            detail="Job description must contain at least 50 characters.",
        )

    allowed_extensions = [".pdf", ".txt", ".docx"]
    filename = resume_file.filename.lower()

    if not any(filename.endswith(ext) for ext in allowed_extensions):
        raise HTTPException(
            status_code=400,
            detail="Only PDF, TXT, and DOCX resume files are supported.",
        )

    file_bytes = await resume_file.read()

    if not file_bytes:
        raise HTTPException(
            status_code=400,
            detail="Uploaded resume file is empty.",
        )

    try:
        result = analyze_resume_against_job(
            file_bytes=file_bytes,
            filename=filename,
            job_description=job_description,
        )
        return result

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Resume analysis failed: {str(error)}",
        )
