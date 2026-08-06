export type TranscriptItem = {
  id: string;
  speaker: string;
  text: string;
  timestamp: string;
  isQuestion: boolean;
};

export type ServerMessage =
  | { type: "session.started"; interviewId: string }
  | { type: "timeline.snapshot"; items: TranscriptItem[] }
  | { type: "transcript.partial"; text: string }
  | { type: "transcript.final"; item: TranscriptItem }
  | { type: "answer.started"; questionId: string }
  | { type: "answer.delta"; questionId: string; delta: string }
  | { type: "answer.completed"; questionId: string }
  | { type: "error"; message: string };

type SocketHandlers = {
  onOpen: () => void;
  onClose: () => void;
  onError: () => void;
  onMessage: (message: ServerMessage) => void;
};

export class ConversationSocket {
  private socket?: WebSocket;

  connect(handlers: SocketHandlers, interviewId?: string) {
    const protocol = window.location.protocol === "https:" ? "wss" : "ws";
    const host = import.meta.env.VITE_API_HOST ?? window.location.host;
    const query = interviewId ? `?interviewId=${encodeURIComponent(interviewId)}` : "";
    this.socket = new WebSocket(`${protocol}://${host}/ws/conversation${query}`);
    this.socket.onopen = handlers.onOpen;
    this.socket.onclose = handlers.onClose;
    this.socket.onerror = handlers.onError;
    this.socket.onmessage = (event) => handlers.onMessage(JSON.parse(event.data));
  }

  sendPartial(text: string) {
    this.send({ type: "transcript.partial", text });
  }

  sendFinal(text: string) {
    this.send({ type: "transcript.final", text, speaker: "Speaker 1" });
  }

  requestAnswer(questionId: string) {
    this.send({ type: "answer.generate", questionId });
  }

  close() {
    this.socket?.close();
  }

  private send(payload: unknown) {
    if (this.socket?.readyState === WebSocket.OPEN) {
      this.socket.send(JSON.stringify(payload));
    }
  }
}
