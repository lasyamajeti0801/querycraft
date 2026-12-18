export function CohortRetentionMatrix({ cohorts }: { cohorts: { cohort: string; rates: number[] }[] }) {
  return (
    <div className="overflow-x-auto text-xs">
      <table className="w-full border-collapse">
        <thead>
          <tr><th className="p-2 text-left">Cohort</th><th className="p-2">M0</th><th className="p-2">M1</th><th className="p-2">M2</th></tr>
        </thead>
        <tbody>
          {cohorts.map((c) => (
            <tr key={c.cohort}>
              <td className="p-2 font-medium">{c.cohort}</td>
              {c.rates.map((r, i) => <td key={i} className="p-2 text-center font-mono">{r}%</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
