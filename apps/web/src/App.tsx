import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppLayout } from "./components/AppLayout";
import { DashboardPage } from "./features/dashboard/DashboardPage";
import { DiagnosticsPage } from "./features/diagnostics/DiagnosticsPage";
import { SystemPage } from "./features/hardware/SystemPage";
import { JobPage } from "./features/jobs/JobPage";
import { JobsPage } from "./features/jobs/JobsPage";
import { ModelsPage } from "./features/models/ModelsPage";
import { NewWorkPage } from "./features/prompts/NewWorkPage";
import { ReportsPage } from "./features/reports/ReportsPage";
import { SessionsPage } from "./features/sessions/SessionsPage";
import { SettingsPage } from "./features/settings/SettingsPage";

export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppLayout />}>
          <Route index element={<DashboardPage />} />
          <Route path="new" element={<NewWorkPage />} />
          <Route path="sessions" element={<SessionsPage />} />
          <Route path="sessions/:sessionId" element={<SessionsPage />} />
          <Route path="jobs" element={<JobsPage />} />
          <Route path="jobs/:jobId" element={<JobPage />} />
          <Route path="models" element={<ModelsPage />} />
          <Route path="system" element={<SystemPage />} />
          <Route path="diagnostics" element={<DiagnosticsPage />} />
          <Route path="settings" element={<SettingsPage />} />
          <Route path="reports" element={<ReportsPage />} />
          <Route path="reports/:jobId" element={<ReportsPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
