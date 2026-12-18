import { useEffect, useState } from "react";
import { apiRequest } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

interface HistoryItem {
  id: string;
  sql_text: string;
  status: string;
  row_count: number;
  execution_ms: number;
  cache_hit: boolean;
  created_at: string;
}

export function QueryHistoryPage() {
  const [items, setItems] = useState<HistoryItem[]>([]);

  useEffect(() => {
    apiRequest<HistoryItem[]>("/queries/history")
      .then(setItems)
      .catch(() => {});
  }, []);

  return (
    <Card>
      <CardHeader><CardTitle>Query Execution History & Performance</CardTitle></CardHeader>
      <CardContent className="space-y-3">
        {items.length === 0 ? (
          <p className="text-sm text-slate-500">No query executions recorded yet.</p>
        ) : (
          items.map((item) => (
            <div key={item.id} className="rounded-lg border p-3 space-y-2 dark:border-slate-800">
              <div className="flex flex-wrap items-center gap-2 text-xs">
                <Badge variant={item.status === "completed" ? "success" : item.status === "failed" ? "danger" : "warning"}>
                  {item.status}
                </Badge>
                <Badge>{item.row_count} rows</Badge>
                <Badge variant="info">{item.execution_ms} ms</Badge>
                {item.cache_hit && <Badge variant="success">Cache Hit</Badge>}
              </div>
              <pre className="rounded bg-slate-950 p-2 font-mono text-xs text-slate-100 overflow-x-auto">{item.sql_text}</pre>
            </div>
          ))
        )}
      </CardContent>
    </Card>
  );
}
