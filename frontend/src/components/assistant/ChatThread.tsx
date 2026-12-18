import { Badge } from "@/components/ui/badge";

export interface ChatTurn {
  id: string;
  role: "user" | "assistant";
  content: string;
  generated_sql?: string | null;
  confidence?: number | null;
  intent?: string | null;
  clarification_needed?: boolean;
}

export function ChatThread({
  turns,
  onUseSql,
}: {
  turns: ChatTurn[];
  onUseSql?: (sql: string) => void;
}) {
  return (
    <div className="space-y-4">
      {turns.map((turn) => (
        <div
          key={turn.id}
          className={`rounded-xl border p-4 ${
            turn.role === "user"
              ? "ml-auto max-w-2xl bg-brand-50 border-brand-200 dark:bg-brand-900/20 dark:border-brand-800"
              : "max-w-3xl bg-white border-slate-200 dark:bg-slate-900 dark:border-slate-800"
          }`}
        >
          <div className="flex items-center gap-2 mb-1.5">
            <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              {turn.role === "user" ? "You" : "QueryCraft AI"}
            </span>
            {turn.intent && <Badge variant="info">{turn.intent}</Badge>}
            {typeof turn.confidence === "number" && (
              <Badge variant={turn.confidence >= 0.8 ? "success" : "warning"}>
                Confidence {Math.round(turn.confidence * 100)}%
              </Badge>
            )}
          </div>
          <p className="text-sm whitespace-pre-wrap">{turn.content}</p>
          {turn.generated_sql && (
            <div className="mt-3 rounded-lg bg-slate-950 p-3 text-xs text-slate-100 font-mono overflow-x-auto">
              <pre>{turn.generated_sql}</pre>
              {onUseSql && (
                <button
                  type="button"
                  onClick={() => onUseSql(turn.generated_sql!)}
                  className="mt-2 rounded bg-brand-600 px-2.5 py-1 text-[11px] font-sans text-white hover:bg-brand-700"
                >
                  Open in SQL Editor & Execute
                </button>
              )}
            </div>
          )}
        </div>
      ))}
    </div>
  );
}
