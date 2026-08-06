import { act, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { Conversation } from "./Conversation";

const handlersRef: { current: any } = { current: null };

vi.mock("../services/websocket", async () => {
  const actual = await vi.importActual<typeof import("../services/websocket")>("../services/websocket");
  return {
    ...actual,
    ConversationSocket: vi.fn().mockImplementation(function FakeConversationSocket() {
      return {
        connect: (handlers: any) => {
          handlersRef.current = handlers;
          handlers.onOpen();
        },
        sendPartial: vi.fn(),
        sendFinal: vi.fn(),
        requestAnswer: vi.fn(),
        close: vi.fn(),
      };
    }),
  };
});

vi.mock("../services/speech", () => ({
  createSpeechRecognizer: vi.fn(),
  isSpeechRecognitionSupported: vi.fn().mockReturnValue(true),
}));

describe("Conversation", () => {
  beforeEach(() => {
    handlersRef.current = null;
  });

  it("shows connected status once the socket opens", () => {
    render(<Conversation />);

    expect(screen.getByText("Online")).toBeInTheDocument();
  });

  it("renders a detected question and streams an answer through the socket message flow", async () => {
    render(<Conversation />);

    act(() => {
      handlersRef.current.onMessage({
        type: "transcript.final",
        item: {
          id: "q1",
          speaker: "Speaker 1",
          text: "What is your experience?",
          timestamp: new Date().toISOString(),
          isQuestion: true,
        },
      });
    });

    expect(screen.getAllByText("What is your experience?").length).toBeGreaterThan(0);
    expect(screen.getByText("Generate AI Answer")).toBeInTheDocument();

    act(() => {
      handlersRef.current.onMessage({ type: "answer.started", questionId: "q1" });
      handlersRef.current.onMessage({ type: "answer.delta", questionId: "q1", delta: "Hello" });
      handlersRef.current.onMessage({ type: "answer.delta", questionId: "q1", delta: " world" });
      handlersRef.current.onMessage({ type: "answer.completed", questionId: "q1" });
    });

    await waitFor(() => expect(screen.getByText("Hello world")).toBeInTheDocument());
  });

  it("surfaces a server error message", () => {
    render(<Conversation />);

    act(() => {
      handlersRef.current.onMessage({ type: "error", message: "Something went wrong." });
    });

    expect(screen.getByText("Something went wrong.")).toBeInTheDocument();
  });
});
