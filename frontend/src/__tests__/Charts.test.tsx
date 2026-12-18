import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { KpiCard } from "@/components/charts/KpiCard";

describe("KpiCard", () => {
  it("renders metric label and formatted value", () => {
    render(<KpiCard label="Total Revenue" value="$125,000" subtitle="Q4" />);
    expect(screen.getByText("Total Revenue")).toBeInTheDocument();
    expect(screen.getByText("$125,000")).toBeInTheDocument();
  });
});
