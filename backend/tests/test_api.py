from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "OK"


def test_analyze_resume_txt():
    resume_text = """
    M Praveen Kumar is a software developer with experience in Python, SQL,
    React, FastAPI, Docker, Git, automation, debugging, machine learning,
    data analysis, and production support. He built full-stack AI applications
    and worked on backend APIs and software engineering projects.
    """

    job_description = """
    We are hiring a Software Engineer Intern with skills in Python, SQL,
    React, REST API development, Docker, Git, debugging, communication,
    and problem solving. Experience with machine learning and FastAPI is a plus.
    """

    files = {
        "resume_file": (
            "resume.txt",
            resume_text.encode("utf-8"),
            "text/plain",
        )
    }

    data = {
        "job_description": job_description,
    }

    response = client.post("/api/analyze", files=files, data=data)

    assert response.status_code == 200

    result = response.json()

    assert "match_score" in result
    assert "matched_skills" in result
    assert "missing_skills" in result
    assert "retrieved_evidence" in result
    assert result["match_score"] >= 0
    assert result["match_score"] <= 100
