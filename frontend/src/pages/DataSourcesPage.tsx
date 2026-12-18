import React, { useEffect, useState } from "react";
import { apiRequest } from "@/lib/api";
import { useToast } from "@/components/ui/toast";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { EmptyState } from "@/components/ui/empty-state";
import { SchemaExplorer, SchemaTable } from "@/components/schema/SchemaExplorer";

interface DataSourceItem {
  id: string;
  name: string;
  db_type: string;
  host?: string;
  database_name?: string;
  health_status: string;
}

export function DataSourcesPage() {
  const { notify } = useToast();
  const [sources, setSources] = useState<DataSourceItem[]>([]);
  const [name, setName] = useState("");
  const [dbType, setDbType] = useState("postgresql");
  const [host, setHost] = useState("");
  const [port, setPort] = useState("");
  const [databaseName, setDatabaseName] = useState("");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [selectedSchema, setSelectedSchema] = useState<SchemaTable[]>([]);

  const loadSources = async () => {
    try {
      const data = await apiRequest<DataSourceItem[]>("/datasources");
      setSources(data);
    } catch {
      // ignore if workspace not set
    }
  };

  useEffect(() => {
    loadSources();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest("/datasources", {
      method: "POST",
      body: JSON.stringify({
        name,
        db_type: dbType,
        host: host || undefined,
        port: port ? Number(port) : undefined,
        database_name: databaseName || undefined,
        username: username || undefined,
        password: password || undefined,
      }),
    });
    setName("");
    setPassword("");
    notify({ title: "Data source registered", variant: "success" });
    await loadSources();
  };

  const handleTest = async (id: string) => {
    const res = await apiRequest<{ healthy: boolean; message: string }>(`/datasources/${id}/test`, { method: "POST" });
    notify({ title: res.healthy ? "Connection healthy" : "Connection failed", description: res.message, variant: res.healthy ? "success" : "error" });
    await loadSources();
  };

  const handleDiscover = async (id: string) => {
    const res = await apiRequest<{ tables: SchemaTable[] }>(`/datasources/${id}/schema?refresh=true`);
    setSelectedSchema(res.tables);
  };

  return (
    <div className="grid gap-6 lg:grid-cols-3">
      <div className="lg:col-span-2 space-y-6">
        <Card>
          <CardHeader><CardTitle>Connect Enterprise Database</CardTitle></CardHeader>
          <CardContent>
            <form onSubmit={handleCreate} className="grid gap-3 sm:grid-cols-2">
              <Input placeholder="Connection Name" value={name} onChange={(e) => setName(e.target.value)} required />
              <select
                aria-label="Database type"
                value={dbType}
                onChange={(e) => setDbType(e.target.value)}
                className="h-9 rounded-lg border border-slate-300 px-3 text-sm dark:border-slate-700 dark:bg-slate-950"
              >
                <option value="postgresql">PostgreSQL</option>
                <option value="mysql">MySQL</option>
                <option value="sqlite">SQLite</option>
                <option value="mssql">Microsoft SQL Server</option>
              </select>
              {dbType !== "sqlite" && (
                <>
                  <Input placeholder="Host" value={host} onChange={(e) => setHost(e.target.value)} />
                  <Input placeholder="Port" value={port} onChange={(e) => setPort(e.target.value)} />
                  <Input placeholder="Username (read-only)" value={username} onChange={(e) => setUsername(e.target.value)} />
                  <Input type="password" placeholder="Password" value={password} onChange={(e) => setPassword(e.target.value)} />
                </>
              )}
              <Input
                className="sm:col-span-2"
                placeholder={dbType === "sqlite" ? "SQLite file path (e.g. ./sample.db)" : "Database name"}
                value={databaseName}
                onChange={(e) => setDatabaseName(e.target.value)}
              />
              <Button type="submit" className="sm:col-span-2">Save Encrypted Connection</Button>
            </form>
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>Connected Data Sources</CardTitle></CardHeader>
          <CardContent className="space-y-3">
            {sources.length === 0 ? (
              <EmptyState title="No data sources" description="Register a PostgreSQL, MySQL, SQLite, or MSSQL read-only connection above." />
            ) : (
              sources.map((s) => (
                <div key={s.id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border p-3 dark:border-slate-800">
                  <div>
                    <p className="font-medium text-sm">{s.name}</p>
                    <p className="text-xs text-slate-500">{s.db_type} {s.database_name ? `· ${s.database_name}` : ""}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge variant={s.health_status === "healthy" ? "success" : s.health_status === "unhealthy" ? "danger" : "default"}>
                      {s.health_status}
                    </Badge>
                    <Button size="sm" variant="outline" onClick={() => handleTest(s.id)}>Test</Button>
                    <Button size="sm" variant="secondary" onClick={() => handleDiscover(s.id)}>Schema</Button>
                  </div>
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader><CardTitle>Schema Explorer</CardTitle></CardHeader>
        <CardContent>
          <SchemaExplorer tables={selectedSchema} />
        </CardContent>
      </Card>
    </div>
  );
}
