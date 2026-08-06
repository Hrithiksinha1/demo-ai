import { useEffect, useMemo, useRef, useState } from "react";
import { AIAnswer } from "./AIAnswer";
import { Controls } from "./Controls";
import { Transcript } from "./Transcript";
import { createSpeechRecognizer, type SpeechHandle } from "../services/speech";
import { ConversationSocket, type ServerMessage, type TranscriptItem } from "../services/websocket";

type ConversationProps = {
  resumeInterviewId?: string;
  onStartNew?: () => void;
};

export function Conversation({ resumeInterviewId, onStartNew }: ConversationProps) {
  const socketRef = useRef<ConversationSocket | null>(null);
  const speechRef = useRef<SpeechHandle | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [isGenerating, setIsGenerating] = useState(false);
  const [partialTranscript, setPartialTranscript] = useState("");
  const [timeline, setTimeline] = useState<TranscriptItem[]>([]);
  const [answer, setAnswer] = useState("");
  const [error, setError] = useState<string>();
  const [notice, setNotice] = useState<string>();
  const [sessionId, setSessionId] = useState<string>();
  const [connectAttempt, setConnectAttempt] = useState(0);

  const latestQuestion = useMemo(() => [...timeline].reverse().find((item) => item.isQuestion), [timeline]);

  useEffect(() => {
    const socket = new ConversationSocket();
    socketRef.current = socket;

    socket.connect(
      {
        onOpen: () => {
          setIsConnected(true);
          setError(undefined);
        },
        onClose: () => {
          setIsConnected(false);
          setIsListening(false);
        },
        onError: () => setError("WebSocket connection failed. Is the backend running?"),
        onMessage: handleServerMessage,
      },
      resumeInterviewId,
    );

    return () => {
      speechRef.current?.stop();
      socket.close();
    };
  }, [resumeInterviewId, connectAttempt]);

  function handleServerMessage(message: ServerMessage) {
    if (message.type === "session.started") {
      setSessionId(message.interviewId);
    }

    if (message.type === "timeline.snapshot") {
      setTimeline(message.items);
    }

    if (message.type === "transcript.partial") {
      setPartialTranscript(message.text);
    }

    if (message.type === "transcript.final") {
      setPartialTranscript("");
      setTimeline((current) => [...current, message.item]);
    }

    if (message.type === "answer.started") {
      setAnswer("");
      setIsGenerating(true);
    }

    if (message.type === "answer.delta") {
      setAnswer((current) => current + message.delta);
    }

    if (message.type === "answer.completed") {
      setIsGenerating(false);
    }

    if (message.type === "error") {
      setError(message.message);
      setIsGenerating(false);
    }
  }

  function reconnect() {
    setError(undefined);
    socketRef.current?.close();
    setConnectAttempt((attempt) => attempt + 1);
  }

  async function startListening() {
    try {
      setError(undefined);
      setNotice(undefined);
      const recognizer = await createSpeechRecognizer({
        onPartial: (text) => socketRef.current?.sendPartial(text),
        onFinal: (text) => socketRef.current?.sendFinal(text),
        onError: (message) => setError(message),
        onNotice: (message) => setNotice(message),
      });

      speechRef.current = recognizer;
      await recognizer.start();
      setIsListening(true);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Unable to start microphone capture.");
    }
  }

  async function stopListening() {
    await speechRef.current?.stop();
    setIsListening(false);
  }

  function generateAnswer() {
    if (!latestQuestion) return;
    setError(undefined);
    socketRef.current?.requestAnswer(latestQuestion.id);
  }

  return (
    <section className="workspace">
      <div className="title-block">
        <p className="eyebrow">Interview Assistant{sessionId ? ` · Session ${sessionId.slice(0, 8)}` : ""}</p>
        <div className="title-row">
          <h1>Real-time voice intelligence</h1>
          {resumeInterviewId && onStartNew ? (
            <button className="secondary-button" onClick={onStartNew}>
              Start New Session
            </button>
          ) : null}
        </div>
      </div>
      <div className="content-grid">
        <Transcript partialTranscript={partialTranscript} timeline={timeline} />
        <div className="side-stack">
          <Controls
            error={error}
            hasQuestion={Boolean(latestQuestion)}
            isConnected={isConnected}
            isGenerating={isGenerating}
            isListening={isListening}
            latestQuestion={latestQuestion?.text}
            notice={notice}
            onGenerate={generateAnswer}
            onReconnect={reconnect}
            onStart={startListening}
            onStop={stopListening}
          />
          <AIAnswer answer={answer} isStreaming={isGenerating} />
        </div>
      </div>
    </section>
  );
}
