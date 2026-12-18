import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export interface InsightsPayload {
  executive_summary: string;
  observed_data: string[];
  ai_interpretations: string[];
  recommendations: string[];
  forecast?: { metric?: string; forecast: { step: number; predicted_value: number }[] };
}

export function InsightsPanel({ insights }: { insights: InsightsPayload }) {
  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle className="text-sm">Business Insights & Executive Summary</CardTitle>
          <Badge variant="info">Observed vs AI-Interpreted</Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-4 text-xs">
        <p className="rounded-lg bg-slate-100 p-3 text-sm font-medium dark:bg-slate-800">
          {insights.executive_summary}
        </p>

        <div className="grid gap-4 md:grid-cols-2">
          <div className="space-y-2 rounded-lg border p-3 dark:border-slate-800">
            <Badge variant="success">Observed Data (Verified)</Badge>
            <ul className="list-disc pl-4 space-y-1">
              {insights.observed_data.map((item, idx) => (
                <li key={idx}>{item}</li>
              ))}
            </ul>
          </div>

          <div className="space-y-2 rounded-lg border p-3 dark:border-slate-800">
            <Badge variant="warning">AI Interpretations & Recommendations</Badge>
            <ul className="list-disc pl-4 space-y-1">
              {insights.ai_interpretations.map((item, idx) => (
                <li key={`i-${idx}`}>{item}</li>
              ))}
              {insights.recommendations.map((item, idx) => (
                <li key={`r-${idx}`} className="font-medium text-brand-600 dark:text-brand-400">
                  {item}
                </li>
              ))}
            </ul>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
