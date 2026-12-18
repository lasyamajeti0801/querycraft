import { SchemaTable } from "@/components/schema/SchemaExplorer";

export function getSqlAutocompleteTokens(tables: SchemaTable[]): string[] {
  const keywords = ["SELECT", "FROM", "WHERE", "GROUP BY", "ORDER BY", "INNER JOIN", "LIMIT", "WITH"];
  const schemaTokens = tables.flatMap((t) => [t.name, ...t.columns.map((c) => `${t.name}.${c.name}`)]);
  return [...keywords, ...schemaTokens];
}
