import { BrowserRouter, Route, Routes } from "react-router-dom";
import { ThemeProvider } from "@/contexts/ThemeContext";
import { AuthProvider } from "@/contexts/AuthContext";
import { ToastProvider } from "@/components/ui/toast";
import { AppShell } from "@/components/layout/AppShell";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { LoginPage } from "@/pages/LoginPage";
import { RegisterPage } from "@/pages/RegisterPage";
import { AccountSettingsPage } from "@/pages/AccountSettingsPage";
import { WorkspaceSettingsPage } from "@/pages/WorkspaceSettingsPage";
import { DataSourcesPage } from "@/pages/DataSourcesPage";
import { DatasetsPage } from "@/pages/DatasetsPage";
import { AssistantPage } from "@/pages/AssistantPage";
import { SqlEditorPage } from "@/pages/SqlEditorPage";
import { SecurityPage } from "@/pages/SecurityPage";
import { QueryHistoryPage } from "@/pages/QueryHistoryPage";
import { DashboardsPage } from "@/pages/DashboardsPage";
import { ReportsPage } from "@/pages/ReportsPage";

function PlaceholderWorkspace({ title }: { title: string }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
      </CardHeader>
      <CardContent>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Module workspace initialized and ready for feature integration.
        </p>
      </CardContent>
    </Card>
  );
}

export default function App() {
  return (
    <ThemeProvider>
      <ToastProvider>
        <AuthProvider>
          <BrowserRouter>
            <Routes>
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />
              <Route
                path="/*"
                element={
                  <AppShell>
                    <Routes>
                      <Route path="/" element={<DashboardsPage />} />
                      <Route path="/assistant" element={<AssistantPage />} />
                      <Route path="/sql-editor" element={<SqlEditorPage />} />
                      <Route path="/dashboards" element={<DashboardsPage />} />
                      <Route path="/datasources" element={<DataSourcesPage />} />
                      <Route path="/datasets" element={<DatasetsPage />} />
                      <Route path="/history" element={<QueryHistoryPage />} />
                      <Route path="/reports" element={<ReportsPage />} />
                      <Route path="/security" element={<SecurityPage />} />
                      <Route path="/workspaces" element={<WorkspaceSettingsPage />} />
                      <Route path="/admin" element={<PlaceholderWorkspace title="Enterprise Admin" />} />
                      <Route path="/account" element={<AccountSettingsPage />} />
                    </Routes>
                  </AppShell>
                }
              />
            </Routes>
          </BrowserRouter>
        </AuthProvider>
      </ToastProvider>
    </ThemeProvider>
  );
}
