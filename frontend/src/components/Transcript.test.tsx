import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { Transcript } from "./Transcript";
import type { TranscriptItem } from "../services/websocket";

const questionItem: TranscriptItem = {
  id: "1",
  speaker: "Speaker 1",
  text: "Tell me about yourself",
  timestamp: new Date("2026-01-01T00:00:00Z").toISOString(),
  isQuestion: true,
};

describe("Transcript", () => {
  it("shows an empty state with no timeline or partial transcript", () => {
    render(<Transcript partialTranscript="" timeline={[]} />);

    expect(screen.getByText(/start listening/i)).toBeInTheDocument();
  });

  it("renders timeline items and marks questions", () => {
    render(<Transcript partialTranscript="" timeline={[questionItem]} />);

    expect(screen.getByText("Tell me about yourself")).toBeInTheDocument();
    expect(screen.getByText("Question")).toBeInTheDocument();
  });

  it("renders the partial transcript as a listening item", () => {
    render(<Transcript partialTranscript="Speaking now" timeline={[]} />);

    expect(screen.getByText("Speaking now")).toBeInTheDocument();
    expect(screen.getByText("Listening")).toBeInTheDocument();
  });
});
