type ControlsProps = {
  error?: string;
  isConnected: boolean;
  isListening: boolean;
  hasQuestion: boolean;
  isGenerating: boolean;
  latestQuestion?: string;
  onStart: () => void;
  onStop: () => void;
  onGenerate: () => void;
};

export function Controls({
  error,
  isConnected,
  isListening,
  hasQuestion,
  isGenerating,
  latestQuestion,
  onStart,
  onStop,
  onGenerate,
}: ControlsProps) {
  return (
    <aside className="panel controls-panel" aria-label="Conversation controls">
      <div className="panel-header">
        <div>
          <p className="eyebrow">Session</p>
          <h2>Controls</h2>
        </div>
        <span className={isConnected ? "connection online" : "connection"}>{isConnected ? "Online" : "Offline"}</span>
      </div>

      <div className="control-row">
        <button className="primary-button" disabled={isListening || !isConnected} onClick={onStart}>
          Start Listening
        </button>
        <button className="secondary-button" disabled={!isListening} onClick={onStop}>
          Stop
        </button>
      </div>

      {hasQuestion ? (
        <div className="question-card">
          <p className="eyebrow">Question Detected</p>
          <p>{latestQuestion}</p>
          <button className="answer-button" disabled={isGenerating} onClick={onGenerate}>
            {isGenerating ? "Generating..." : "Generate AI Answer"}
          </button>
        </div>
      ) : null}

      {error ? <p className="error-text">{error}</p> : null}
    </aside>
  );
}
