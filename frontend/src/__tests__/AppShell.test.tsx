import { describe, expect, it } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { ThemeProvider } from "@/contexts/ThemeContext";
import { AuthProvider } from "@/contexts/AuthContext";
import { ToastProvider } from "@/components/ui/toast";
import { AppShell } from "@/components/layout/AppShell";
import { InsightsPanel } from "@/components/analytics/InsightsPanel";

describe("AppShell & Accessibility", () => {
  it("renders accessible navigation landmarks and toggles sidebar", () => {
    render(
      <MemoryRouter>
        <ThemeProvider>
          <ToastProvider>
            <AuthProvider>
              <AppShell>
                <div>Workspace Body</div>
              </AppShell>
            </AuthProvider>
          </ToastProvider>
        </ThemeProvider>
      </MemoryRouter>
    );
    expect(screen.getByRole("navigation", { name: /primary navigation/i })).toBeInTheDocument();
    expect(screen.getByRole("searchbox", { name: /global workspace search/i })).toBeInTheDocument();
    const toggleBtn = screen.getByRole("button", { name: /collapse sidebar/i });
    fireEvent.click(toggleBtn);
    expect(screen.getByRole("button", { name: /expand sidebar/i })).toBeInTheDocument();
  });

  it("distinguishes observed data from AI interpretations", () => {
    render(
      <InsightsPanel
        insights={{
          executive_summary: "Revenue grew 12% QoQ.",
          observed_data: ["Observed total revenue = 100000"],
          ai_interpretations: ["Growth driven by EMEA"],
          recommendations: ["Expand EMEA coverage"],
        }}
      />
    );
    expect(screen.getByText(/Observed Data \(Verified\)/i)).toBeInTheDocument();
    expect(screen.getByText(/AI Interpretations & Recommendations/i)).toBeInTheDocument();
  });
});
