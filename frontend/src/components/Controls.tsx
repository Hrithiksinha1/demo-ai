type ControlsProps = {
  error?: string;
  notice?: string;
  isConnected: boolean;
  isListening: boolean;
  hasQuestion: boolean;
  isGenerating: boolean;
  latestQuestion?: string;
  onStart: () => void;
  onStop: () => void;
  onGenerate: () => void;
  onReconnect?: () => void;
};

export function Controls({
  error,
  notice,
  isConnected,
  isListening,
  hasQuestion,
  isGenerating,
  latestQuestion,
  onStart,
  onStop,
  onGenerate,
  onReconnect,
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
        {!isConnected && onReconnect ? (
          <button className="secondary-button" onClick={onReconnect}>
            Reconnect
          </button>
        ) : null}
      </div>

      {!isConnected ? (
        <p className="empty-state">
          Listening needs the backend session. Start the API (<code>uvicorn app.main:app --reload --port 8000</code>)
          and reconnect.
        </p>
      ) : null}

      {hasQuestion ? (
        <div className="question-card">
          <p className="eyebrow">Question Detected</p>
          <p>{latestQuestion}</p>
          <button className="answer-button" disabled={isGenerating} onClick={onGenerate}>
            {isGenerating ? "Generating..." : "Generate AI Answer"}
          </button>
        </div>
      ) : null}

      {notice ? <p className="empty-state">{notice}</p> : null}
      {error ? <p className="error-text">{error}</p> : null}
    </aside>
  );
}
