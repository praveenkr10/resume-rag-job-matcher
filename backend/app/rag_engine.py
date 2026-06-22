import io
import re
from collections import Counter
from typing import List, Dict, Any

import numpy as np
from docx import Document
from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


TECH_SKILLS = [
    "python", "java", "javascript", "typescript", "c++", "c#", "sql",
    "react", "node", "fastapi", "django", "flask", "spring boot",
    "html", "css", "rest api", "api", "graphql",
    "machine learning", "deep learning", "artificial intelligence", "ai",
    "data science", "data analysis", "analytics", "statistics",
    "pandas", "numpy", "scikit-learn", "tensorflow", "pytorch",
    "nlp", "rag", "llm", "generative ai", "embeddings",
    "docker", "kubernetes", "aws", "azure", "gcp", "linux",
    "git", "github", "ci/cd", "postgresql", "mysql", "mongodb",
    "tableau", "power bi", "excel", "etl", "data engineering",
    "testing", "pytest", "automation", "shell scripting",
    "agile", "scrum", "jira", "debugging", "production support",
]


SOFT_SKILLS = [
    "communication", "teamwork", "collaboration", "problem solving",
    "analytical", "stakeholder", "leadership", "ownership",
    "adaptability", "learning", "documentation", "presentation",
]


def clean_text(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def extract_text_from_pdf(file_bytes: bytes) -> str:
    extracted_parts = []
    pypdf_error = None

    try:
        pdf_reader = PdfReader(io.BytesIO(file_bytes))

        for page in pdf_reader.pages:
            page_text = page.extract_text() or ""
            extracted_parts.append(page_text)

        extracted_text = clean_text("\n".join(extracted_parts))

        if len(extracted_text) >= 100:
            return extracted_text

    except Exception as error:
        pypdf_error = str(error)

    try:
        import fitz

        document = fitz.open(stream=file_bytes, filetype="pdf")
        fitz_parts = []

        for page in document:
            fitz_parts.append(page.get_text("text"))

        document.close()

        extracted_text = clean_text("\n".join(fitz_parts))

        if len(extracted_text) >= 100:
            return extracted_text

    except Exception as error:
        raise ValueError(
            f"Could not extract enough text from the PDF. "
            f"pypdf error: {pypdf_error}; PyMuPDF error: {str(error)}"
        )

    raise ValueError(
        "Could not extract enough text from the PDF. "
        "The resume may be image-based or scanned. Please try a DOCX, TXT, or freshly exported text-based PDF."
    )


def extract_text_from_docx(file_bytes: bytes) -> str:
    document = Document(io.BytesIO(file_bytes))
    paragraphs = [paragraph.text for paragraph in document.paragraphs]
    return clean_text("\n".join(paragraphs))


def extract_text_from_txt(file_bytes: bytes) -> str:
    try:
        text = file_bytes.decode("utf-8")
    except UnicodeDecodeError:
        text = file_bytes.decode("latin-1")

    return clean_text(text)


def extract_resume_text(file_bytes: bytes, filename: str) -> str:
    filename = filename.lower()

    if filename.endswith(".pdf"):
        return extract_text_from_pdf(file_bytes)

    if filename.endswith(".docx"):
        return extract_text_from_docx(file_bytes)

    if filename.endswith(".txt"):
        return extract_text_from_txt(file_bytes)

    raise ValueError("Unsupported file type.")


def chunk_text(text: str, chunk_size: int = 90, overlap: int = 25) -> List[str]:
    words = text.split()

    if len(words) <= chunk_size:
        return [text]

    chunks = []
    start = 0

    while start < len(words):
        end = start + chunk_size
        chunk = " ".join(words[start:end])
        chunks.append(chunk)
        start += chunk_size - overlap

    return chunks


def extract_skills(text: str) -> List[str]:
    text_lower = text.lower()
    found = []

    for skill in TECH_SKILLS + SOFT_SKILLS:
        pattern = r"(?<![a-zA-Z0-9+#])" + re.escape(skill.lower()) + r"(?![a-zA-Z0-9+#])"
        if re.search(pattern, text_lower):
            found.append(skill)

    return sorted(set(found))


def retrieve_relevant_chunks(
    resume_chunks: List[str],
    job_description: str,
    top_k: int = 5,
) -> List[Dict[str, Any]]:
    if not resume_chunks:
        return []

    documents = resume_chunks + [job_description]

    vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2),
        max_features=5000,
    )

    tfidf_matrix = vectorizer.fit_transform(documents)
    resume_vectors = tfidf_matrix[:-1]
    job_vector = tfidf_matrix[-1]

    similarities = cosine_similarity(job_vector, resume_vectors).flatten()
    top_indices = similarities.argsort()[::-1][:top_k]

    retrieved = []

    for rank, index in enumerate(top_indices, start=1):
        retrieved.append(
            {
                "rank": rank,
                "similarity_score": round(float(similarities[index]), 4),
                "evidence": resume_chunks[index],
            }
        )

    return retrieved


def calculate_match_score(
    resume_skills: List[str],
    job_skills: List[str],
    retrieved_chunks: List[Dict[str, Any]],
) -> int:
    if not job_skills:
        avg_similarity = (
            np.mean([chunk["similarity_score"] for chunk in retrieved_chunks])
            if retrieved_chunks
            else 0
        )
        return int(min(100, round(avg_similarity * 100)))

    matched_skills = set(resume_skills).intersection(set(job_skills))
    skill_score = len(matched_skills) / len(job_skills)

    avg_similarity = (
        np.mean([chunk["similarity_score"] for chunk in retrieved_chunks])
        if retrieved_chunks
        else 0
    )

    final_score = (0.7 * skill_score) + (0.3 * min(avg_similarity * 2, 1.0))

    return int(round(final_score * 100))


def build_summary(match_score: int, matched_skills: List[str], missing_skills: List[str]) -> str:
    if match_score >= 75:
        fit = "strong"
    elif match_score >= 50:
        fit = "moderate"
    else:
        fit = "developing"

    return (
        f"The resume shows a {fit} match for this role with a match score of {match_score}%. "
        f"It matches {len(matched_skills)} key skills and is missing or under-emphasising "
        f"{len(missing_skills)} important skills from the job description."
    )


def generate_recommendations(missing_skills: List[str], matched_skills: List[str]) -> List[str]:
    recommendations = []

    if missing_skills:
        top_missing = ", ".join(missing_skills[:6])
        recommendations.append(
            f"Add or strengthen evidence for these role-relevant skills if you genuinely have them: {top_missing}."
        )

    if matched_skills:
        top_matched = ", ".join(matched_skills[:6])
        recommendations.append(
            f"Keep the strongest matched skills visible near the top of the resume: {top_matched}."
        )

    recommendations.extend(
        [
            "Rewrite project and experience bullets using action verbs, measurable outcomes, and technology keywords from the job description.",
            "Add a short project link or GitHub link when the project is complete and clean.",
            "Make sure the top third of the resume clearly shows the most relevant technical skills for the target role.",
        ]
    )

    return recommendations


def generate_cover_letter_points(
    matched_skills: List[str],
    retrieved_chunks: List[Dict[str, Any]],
) -> List[str]:
    points = []

    if matched_skills:
        points.append(
            f"Emphasise relevant technical skills such as {', '.join(matched_skills[:5])}."
        )

    if retrieved_chunks:
        best_evidence = retrieved_chunks[0]["evidence"]
        short_evidence = best_evidence[:280] + "..." if len(best_evidence) > 280 else best_evidence
        points.append(
            f"Use this resume evidence as a supporting example: {short_evidence}"
        )

    points.append(
        "Mention your interest in contributing to real production systems, learning quickly, and collaborating with engineering teams."
    )

    return points


def keyword_frequency(text: str, top_n: int = 12) -> List[Dict[str, Any]]:
    words = re.findall(r"\b[a-zA-Z][a-zA-Z+#.-]{2,}\b", text.lower())

    stop_words = {
        "and", "the", "for", "with", "this", "that", "you", "your",
        "are", "will", "from", "our", "can", "has", "have", "using",
        "into", "role", "work", "team", "experience", "skills",
    }

    filtered_words = [word for word in words if word not in stop_words]
    counts = Counter(filtered_words)

    return [
        {"keyword": word, "count": count}
        for word, count in counts.most_common(top_n)
    ]


def analyze_resume_against_job(
    file_bytes: bytes,
    filename: str,
    job_description: str,
) -> Dict[str, Any]:
    resume_text = extract_resume_text(file_bytes, filename)

    if len(resume_text) < 100:
        raise ValueError(
            "Could not extract enough text from the resume. Please try DOCX, TXT, or a text-based PDF."
        )

    resume_chunks = chunk_text(resume_text)
    retrieved_chunks = retrieve_relevant_chunks(resume_chunks, job_description)

    resume_skills = extract_skills(resume_text)
    job_skills = extract_skills(job_description)

    matched_skills = sorted(set(resume_skills).intersection(set(job_skills)))
    missing_skills = sorted(set(job_skills).difference(set(resume_skills)))

    match_score = calculate_match_score(
        resume_skills=resume_skills,
        job_skills=job_skills,
        retrieved_chunks=retrieved_chunks,
    )

    summary = build_summary(match_score, matched_skills, missing_skills)
    recommendations = generate_recommendations(missing_skills, matched_skills)
    cover_letter_points = generate_cover_letter_points(matched_skills, retrieved_chunks)

    return {
        "match_score": match_score,
        "summary": summary,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "resume_skills_detected": resume_skills,
        "job_skills_detected": job_skills,
        "retrieved_evidence": retrieved_chunks,
        "recommendations": recommendations,
        "cover_letter_points": cover_letter_points,
        "job_keyword_frequency": keyword_frequency(job_description),
        "metadata": {
            "filename": filename,
            "resume_word_count": len(resume_text.split()),
            "resume_chunk_count": len(resume_chunks),
            "retrieval_method": "TF-IDF vector retrieval",
        },
    }
