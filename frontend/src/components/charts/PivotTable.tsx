export function PivotTable({
  rows,
  xKey,
  yKey,
  valueKey,
}: {
  rows: Record<string, unknown>[];
  xKey: string;
  yKey: string;
  valueKey: string;
}) {
  const rowLabels = Array.from(new Set(rows.map((r) => String(r[xKey] ?? ""))));
  const colLabels = Array.from(new Set(rows.map((r) => String(r[yKey] ?? ""))));

  const lookup = new Map<string, number>();
  for (const r of rows) {
    const key = `${r[xKey]}||${r[yKey]}`;
    lookup.set(key, (lookup.get(key) || 0) + Number(r[valueKey] || 0));
  }

  return (
    <div className="overflow-x-auto rounded-lg border border-slate-200 dark:border-slate-800">
      <table className="w-full text-xs border-collapse">
        <thead className="bg-slate-100 dark:bg-slate-900">
          <tr>
            <th className="px-3 py-2 text-left border-b dark:border-slate-800">{xKey} / {yKey}</th>
            {colLabels.map((c) => (
              <th key={c} className="px-3 py-2 text-right border-b dark:border-slate-800">{c}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rowLabels.map((rl) => (
            <tr key={rl} className="border-b dark:border-slate-800">
              <td className="px-3 py-2 font-medium">{rl}</td>
              {colLabels.map((cl) => (
                <td key={cl} className="px-3 py-2 text-right font-mono">
                  {(lookup.get(`${rl}||${cl}`) ?? 0).toLocaleString()}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
