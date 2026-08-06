import { useEffect, useRef, useState } from "react";
import {
  activateResume,
  deleteResume,
  listResumes,
  uploadResume,
  type ResumeSummary,
} from "../services/resumeApi";

export function ResumeUpload() {
  const [resumes, setResumes] = useState<ResumeSummary[]>([]);
  const [isUploading, setIsUploading] = useState(false);
  const [error, setError] = useState<string>();
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    refresh();
  }, []);

  async function refresh() {
    try {
      setResumes(await listResumes());
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Failed to load resumes.");
    }
  }

  async function handleFileSelected(event: React.ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) return;

    setIsUploading(true);
    setError(undefined);
    try {
      await uploadResume(file);
      await refresh();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Failed to upload resume.");
    } finally {
      setIsUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  }

  async function handleActivate(id: string) {
    setError(undefined);
    try {
      await activateResume(id);
      await refresh();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Failed to activate resume.");
    }
  }

  async function handleDelete(id: string) {
    setError(undefined);
    try {
      await deleteResume(id);
      await refresh();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Failed to delete resume.");
    }
  }

  const activeResume = resumes.find((resume) => resume.isActive);

  return (
    <section className="workspace">
      <div className="title-block">
        <p className="eyebrow">Personalization</p>
        <h1>Resume</h1>
      </div>

      <section className="panel resume-panel" aria-label="Resume upload">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Active Profile</p>
            <h2>{activeResume ? activeResume.filename : "No resume uploaded yet"}</h2>
          </div>
        </div>

        <div className="resume-body">
          <p className="empty-state">
            Upload a PDF, DOCX, or plain-text resume. Generated answers will draw on it instead of a generic profile.
          </p>

          <label className="upload-control">
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.docx,.txt,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,text/plain"
              onChange={handleFileSelected}
              disabled={isUploading}
            />
            <span className="primary-button upload-button">{isUploading ? "Uploading..." : "Upload Resume"}</span>
          </label>

          {error ? <p className="error-text">{error}</p> : null}

          <div className="resume-history">
            {resumes.length === 0 ? (
              <p className="empty-state">No resumes uploaded yet.</p>
            ) : (
              resumes.map((resume) => (
                <article className="resume-item" key={resume.id}>
                  <div className="transcript-meta">
                    <strong>{resume.filename}</strong>
                    <time>{new Date(resume.uploadedAt).toLocaleString()}</time>
                    {resume.isActive ? <span className="question-pill">Active</span> : null}
                    {!resume.hasStructuredProfile ? <span className="streaming-label">Basic parsing only</span> : null}
                  </div>
                  <div className="resume-item-actions">
                    {!resume.isActive ? (
                      <button className="secondary-button" onClick={() => handleActivate(resume.id)}>
                        Set Active
                      </button>
                    ) : null}
                    <button className="secondary-button" onClick={() => handleDelete(resume.id)}>
                      Delete
                    </button>
                  </div>
                </article>
              ))
            )}
          </div>
        </div>
      </section>
    </section>
  );
}
