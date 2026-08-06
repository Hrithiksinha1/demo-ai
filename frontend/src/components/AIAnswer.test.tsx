import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { AIAnswer } from "./AIAnswer";

describe("AIAnswer", () => {
  it("shows an empty state when there is no answer yet", () => {
    render(<AIAnswer answer="" isStreaming={false} />);

    expect(screen.getByText(/detected questions can be answered here/i)).toBeInTheDocument();
    expect(screen.queryByText("Generating")).not.toBeInTheDocument();
  });

  it("renders the streamed answer text and a generating label while streaming", () => {
    render(<AIAnswer answer="This is the answer." isStreaming />);

    expect(screen.getByText("This is the answer.")).toBeInTheDocument();
    expect(screen.getByText("Generating")).toBeInTheDocument();
  });
});
