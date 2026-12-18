import { Button } from "@/components/ui/button";

export function ResultsTable({
  columns,
  rows,
  page,
  totalPages,
  onPageChange,
}: {
  columns: string[];
  rows: Record<string, unknown>[];
  page: number;
  totalPages: number;
  onPageChange: (nextPage: number) => void;
}) {
  if (columns.length === 0) {
    return <p className="text-sm text-slate-500">No result columns returned.</p>;
  }

  return (
    <div className="space-y-3">
      <div className="overflow-x-auto rounded-lg border border-slate-200 dark:border-slate-800">
        <table className="w-full text-left text-xs border-collapse">
          <thead className="bg-slate-100 dark:bg-slate-900">
            <tr>
              {columns.map((col) => (
                <th key={col} className="px-3 py-2 font-semibold border-b dark:border-slate-800">
                  {col}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row, idx) => (
              <tr key={idx} className="border-b last:border-b-0 hover:bg-slate-50 dark:border-slate-800 dark:hover:bg-slate-900/60">
                {columns.map((col) => (
                  <td key={col} className="px-3 py-2 whitespace-nowrap font-mono">
                    {row[col] === null || row[col] === undefined ? "NULL" : String(row[col])}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="flex items-center justify-between text-xs text-slate-500">
        <span>Page {page} of {totalPages}</span>
        <div className="flex gap-2">
          <Button size="sm" variant="outline" disabled={page <= 1} onClick={() => onPageChange(page - 1)}>
            Previous
          </Button>
          <Button size="sm" variant="outline" disabled={page >= totalPages} onClick={() => onPageChange(page + 1)}>
            Next
          </Button>
        </div>
      </div>
    </div>
  );
}
