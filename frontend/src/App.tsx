import { useState } from "react";
import { Conversation } from "./components/Conversation";
import { InterviewHistory } from "./components/InterviewHistory";
import { ResumeUpload } from "./components/ResumeUpload";
import "./styles.css";

type View = "interview" | "resume" | "history";

export default function App() {
  const [view, setView] = useState<View>("interview");
  const [resumeInterviewId, setResumeInterviewId] = useState<string>();

  function openInterview(interviewId: string) {
    setResumeInterviewId(interviewId);
    setView("interview");
  }

  function startNewInterview() {
    setResumeInterviewId(undefined);
    setView("interview");
  }

  return (
    <main className="app-shell">
      <nav className="tab-nav" aria-label="Primary">
        <button className={view === "interview" ? "tab-button active" : "tab-button"} onClick={() => setView("interview")}>
          Practice
        </button>
        <button
          className={view === "resume" ? "tab-button active" : "tab-button"}
          onClick={() => setView("resume")}
        >
          Resume
        </button>
        <button
          className={view === "history" ? "tab-button active" : "tab-button"}
          onClick={() => setView("history")}
        >
          History
        </button>
      </nav>

      {view === "interview" ? (
        <Conversation
          key={resumeInterviewId ?? "new"}
          resumeInterviewId={resumeInterviewId}
          onStartNew={startNewInterview}
        />
      ) : null}
      {view === "resume" ? <ResumeUpload /> : null}
      {view === "history" ? <InterviewHistory onOpenInterview={openInterview} /> : null}
    </main>
  );
}
