import React from "react";

interface ErrorBoundaryState {
  hasError: boolean;
  message: string;
}

export class ErrorBoundary extends React.Component<{ children: React.ReactNode }, ErrorBoundaryState> {
  state: ErrorBoundaryState = { hasError: false, message: "" };

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { hasError: true, message: error.message };
  }

  render() {
    if (this.state.hasError) {
      return (
        <div role="alert" className="m-6 rounded-xl border border-rose-300 bg-rose-50 p-6 text-rose-900">
          <h2 className="text-lg font-semibold">Something went wrong</h2>
          <p className="mt-1 text-sm">{this.state.message}</p>
        </div>
      );
    }
    return this.props.children;
  }
}
