import { useEffect, useState } from "react";
import {
  deleteInterview,
  getInterview,
  listInterviews,
  type InterviewDetail,
  type InterviewSummary,
} from "../services/interviewApi";

type InterviewHistoryProps = {
  onOpenInterview: (interviewId: string) => void;
};

export function InterviewHistory({ onOpenInterview }: InterviewHistoryProps) {
  const [interviews, setInterviews] = useState<InterviewSummary[]>([]);
  const [selected, setSelected] = useState<InterviewDetail>();
  const [error, setError] = useState<string>();

  useEffect(() => {
    refresh();
  }, []);

  async function refresh() {
    try {
      setInterviews(await listInterviews());
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Failed to load interview history.");
    }
  }

  async function handleView(id: string) {
    setError(undefined);
    try {
      setSelected(await getInterview(id));
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Failed to load interview.");
    }
  }

  async function handleDelete(id: string) {
    setError(undefined);
    try {
      await deleteInterview(id);
      if (selected?.id === id) setSelected(undefined);
      await refresh();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Failed to delete interview.");
    }
  }

  return (
    <section className="workspace">
      <div className="title-block">
        <p className="eyebrow">Practice Log</p>
        <h1>History</h1>
      </div>

      <div className="content-grid">
        <section className="panel transcript-panel" aria-label="Past interviews">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Sessions</p>
              <h2>Past Practice Sessions</h2>
            </div>
          </div>

          <div className="transcript-stream">
            {error ? <p className="error-text">{error}</p> : null}
            {interviews.length === 0 ? <p className="empty-state">No past sessions yet.</p> : null}

            {interviews.map((interview) => (
              <article className="transcript-item" key={interview.id}>
                <div className="transcript-meta">
                  <strong>{interview.title}</strong>
                  <time>{new Date(interview.createdAt).toLocaleString()}</time>
                </div>
                <div className="resume-item-actions">
                  <button className="secondary-button" onClick={() => handleView(interview.id)}>
                    View
                  </button>
                  <button className="secondary-button" onClick={() => onOpenInterview(interview.id)}>
                    Continue
                  </button>
                  <button className="secondary-button" onClick={() => handleDelete(interview.id)}>
                    Delete
                  </button>
                </div>
              </article>
            ))}
          </div>
        </section>

        <section className="panel answer-panel" aria-label="Selected interview transcript">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Detail</p>
              <h2>{selected ? selected.title : "Select a session"}</h2>
            </div>
          </div>

          <div className="answer-body">
            {!selected ? <p className="empty-state">Choose a session on the left to review it.</p> : null}
            {selected?.transcriptItems.map((item) => (
              <article className="transcript-item" key={item.id}>
                <div className="transcript-meta">
                  <strong>{item.speaker}</strong>
                  <time>{new Date(item.timestamp).toLocaleTimeString()}</time>
                  {item.isQuestion ? <span className="question-pill">Question</span> : null}
                </div>
                <p>{item.text}</p>
                {item.answerText ? <p className="answer-text">{item.answerText}</p> : null}
              </article>
            ))}
          </div>
        </section>
      </div>
    </section>
  );
}
