export function SqlDiffViewer({ before, after }: { before: string; after: string }) {
  return (
    <div className="grid gap-3 md:grid-cols-2 font-mono text-xs">
      <pre className="rounded-lg bg-rose-950/90 p-3 text-rose-100 overflow-x-auto">{before}</pre>
      <pre className="rounded-lg bg-emerald-950/90 p-3 text-emerald-100 overflow-x-auto">{after}</pre>
    </div>
  );
}
