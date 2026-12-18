export function GeospatialMapPlaceholder({ regions }: { regions: { name: string; value: number }[] }) {
  return (
    <div className="grid grid-cols-2 gap-2 text-xs">
      {regions.map((r) => (
        <div key={r.name} className="rounded border p-2 dark:border-slate-800">
          <span className="font-medium">{r.name}</span>: {r.value.toLocaleString()}
        </div>
      ))}
    </div>
  );
}
