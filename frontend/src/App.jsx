import { useState } from "react";
import axios from "axios";
import "./App.css";

const API_BASE_URL = "http://127.0.0.1:8000";

function App() {
  const [resumeFile, setResumeFile] = useState(null);
  const [jobDescription, setJobDescription] = useState("");
  const [result, setResult] = useState(null);
  const [backendStatus, setBackendStatus] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const checkBackend = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/health`);
      setBackendStatus(`${response.data.service} is running successfully.`);
    } catch (err) {
      setBackendStatus("Could not connect to backend. Make sure FastAPI is running on port 8000.");
    }
  };

  const handleAnalyze = async (event) => {
    event.preventDefault();
    setError("");
    setResult(null);

    if (!resumeFile) {
      setError("Please upload a resume file.");
      return;
    }

    if (jobDescription.trim().length < 50) {
      setError("Please paste a proper job description with at least 50 characters.");
      return;
    }

    const formData = new FormData();
    formData.append("resume_file", resumeFile);
    formData.append("job_description", jobDescription);

    try {
      setLoading(true);
      const response = await axios.post(`${API_BASE_URL}/api/analyze`, formData, {
        headers: {
          "Content-Type": "multipart/form-data",
        },
      });
      setResult(response.data);
    } catch (err) {
      if (err.response?.data?.detail) {
        setError(err.response.data.detail);
      } else {
        setError("Something went wrong while analysing the resume.");
      }
    } finally {
      setLoading(false);
    }
  };

  const getScoreLabel = (score) => {
    if (score >= 75) return "Strong Match";
    if (score >= 50) return "Moderate Match";
    return "Developing Match";
  };

  return (
    <div className="app">
      <header className="hero">
        <div>
          <p className="eyebrow">RAG Portfolio Project</p>
          <h1>Resume RAG Job Matcher</h1>
          <p className="subtitle">
            Upload a resume, paste a job description, and get a retrieval-based match analysis,
            missing skills, evidence, and improvement recommendations.
          </p>
          <button className="secondary-button" onClick={checkBackend}>
            Check Backend
          </button>
          {backendStatus && <p className="status">{backendStatus}</p>}
        </div>
      </header>

      <main className="layout">
        <section className="card">
          <h2>Analyse Resume</h2>
          <form onSubmit={handleAnalyze}>
            <label>
              Resume File
              <input
                type="file"
                accept=".pdf,.txt,.docx"
                onChange={(event) => setResumeFile(event.target.files[0])}
              />
            </label>

            <label>
              Job Description
              <textarea
                value={jobDescription}
                onChange={(event) => setJobDescription(event.target.value)}
                placeholder="Paste the full job description here..."
                rows="14"
              />
            </label>

            {error && <p className="error">{error}</p>}

            <button className="primary-button" type="submit" disabled={loading}>
              {loading ? "Analysing..." : "Run RAG Analysis"}
            </button>
          </form>
        </section>

        <section className="card results-card">
          {!result && (
            <div className="empty-state">
              <h2>Results will appear here</h2>
              <p>
                The app retrieves relevant resume evidence, compares it against the job description,
                and generates improvement suggestions.
              </p>
            </div>
          )}

          {result && (
            <div>
              <div className="score-box">
                <p className="score-label">{getScoreLabel(result.match_score)}</p>
                <h2>{result.match_score}%</h2>
                <p>{result.summary}</p>
              </div>

              <div className="section">
                <h3>Matched Skills</h3>
                <div className="tags">
                  {result.matched_skills.length > 0 ? (
                    result.matched_skills.map((skill) => (
                      <span className="tag match" key={skill}>{skill}</span>
                    ))
                  ) : (
                    <p>No matched skills detected.</p>
                  )}
                </div>
              </div>

              <div className="section">
                <h3>Missing or Under-emphasised Skills</h3>
                <div className="tags">
                  {result.missing_skills.length > 0 ? (
                    result.missing_skills.map((skill) => (
                      <span className="tag missing" key={skill}>{skill}</span>
                    ))
                  ) : (
                    <p>No major missing skills detected from the predefined skill list.</p>
                  )}
                </div>
              </div>

              <div className="section">
                <h3>Retrieved Resume Evidence</h3>
                {result.retrieved_evidence.map((item) => (
                  <div className="evidence" key={item.rank}>
                    <strong>Rank {item.rank} | Similarity: {item.similarity_score}</strong>
                    <p>{item.evidence}</p>
                  </div>
                ))}
              </div>

              <div className="section">
                <h3>Recommendations</h3>
                <ul>
                  {result.recommendations.map((rec, index) => (
                    <li key={index}>{rec}</li>
                  ))}
                </ul>
              </div>

              <div className="section">
                <h3>Cover Letter Talking Points</h3>
                <ul>
                  {result.cover_letter_points.map((point, index) => (
                    <li key={index}>{point}</li>
                  ))}
                </ul>
              </div>

              <div className="section">
                <h3>Job Keyword Frequency</h3>
                <div className="keyword-grid">
                  {result.job_keyword_frequency.map((item) => (
                    <div className="keyword" key={item.keyword}>
                      <span>{item.keyword}</span>
                      <strong>{item.count}</strong>
                    </div>
                  ))}
                </div>
              </div>

              <div className="metadata">
                <p>Resume chunks analysed: {result.metadata.resume_chunk_count}</p>
                <p>Retrieval method: {result.metadata.retrieval_method}</p>
              </div>
            </div>
          )}
        </section>
      </main>
    </div>
  );
}

export default App;
