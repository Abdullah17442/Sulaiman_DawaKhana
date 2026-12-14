// @vitest-environment jsdom
import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ResultsPanel } from "@/components/results-panel";

describe("ResultsPanel", () => {
  it("says there are no results before any model has run", () => {
    render(<ResultsPanel predictions={[]} />);

    const panel = screen.getByRole("region", { name: "Model results" });
    expect(within(panel).getByText("No model results yet")).toBeTruthy();
  });
});
