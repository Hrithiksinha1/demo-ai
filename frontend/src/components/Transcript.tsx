import type { TranscriptItem } from "../services/websocket";

type TranscriptProps = {
  partialTranscript: string;
  timeline: TranscriptItem[];
};

export function Transcript({ partialTranscript, timeline }: TranscriptProps) {
  return (
    <section className="panel transcript-panel" aria-label="Live transcript">
      <div className="panel-header">
        <div>
          <p className="eyebrow">Live Transcript</p>
          <h2>Conversation</h2>
        </div>
        <span className="status-dot" aria-label="Listening status" />
      </div>

      <div className="transcript-stream">
        {timeline.length === 0 && !partialTranscript ? (
          <p className="empty-state">Start listening to see the conversation unfold here.</p>
        ) : null}

        {timeline.map((item) => (
          <article className="transcript-item" key={item.id}>
            <div className="transcript-meta">
              <strong>{item.speaker}</strong>
              <time>{new Date(item.timestamp).toLocaleTimeString()}</time>
              {item.isQuestion ? <span className="question-pill">Question</span> : null}
            </div>
            <p>{item.text}</p>
          </article>
        ))}

        {partialTranscript ? (
          <article className="transcript-item partial">
            <div className="transcript-meta">
              <strong>Speaker 1</strong>
              <span>Listening</span>
            </div>
            <p>{partialTranscript}</p>
          </article>
        ) : null}
      </div>
    </section>
  );
}
