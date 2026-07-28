type AIAnswerProps = {
  answer: string;
  isStreaming: boolean;
};

export function AIAnswer({ answer, isStreaming }: AIAnswerProps) {
  return (
    <section className="panel answer-panel" aria-label="AI answer">
      <div className="panel-header">
        <div>
          <p className="eyebrow">Azure OpenAI</p>
          <h2>Streaming Answer</h2>
        </div>
        {isStreaming ? <span className="streaming-label">Generating</span> : null}
      </div>

      <div className="answer-body">
        {answer ? <p>{answer}</p> : <p className="empty-state">Detected questions can be answered here.</p>}
      </div>
    </section>
  );
}
