import { render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi, beforeEach } from "vitest";
import App from "../src/App";

describe("App Phase 1 shell", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("renders DocuMind AI heading and displays connected backend health", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          status: "ok",
          service: "DocuMind AI",
          version: "0.1.0",
          environment: "development",
          python_version: "3.13.14",
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );

    render(<App />);

    expect(screen.getByText("DocuMind AI")).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByText(/Connected \(ok\)/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/Python 3\.13\.14/i)).toBeInTheDocument();
  });
});
