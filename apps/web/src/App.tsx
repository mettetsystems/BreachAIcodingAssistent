import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppLayout } from "./components/AppLayout";
import { DashboardPage } from "./features/dashboard/DashboardPage";
import { SystemPage } from "./features/hardware/SystemPage";
import { JobsPage } from "./features/jobs/JobsPage";
import { ModelsPage } from "./features/models/ModelsPage";
import { NewWorkPage } from "./features/prompts/NewWorkPage";
import { SettingsPage } from "./features/settings/SettingsPage";

export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppLayout />}>
          <Route index element={<DashboardPage />} />
          <Route path="new" element={<NewWorkPage />} />
          <Route path="jobs" element={<JobsPage />} />
          <Route path="models" element={<ModelsPage />} />
          <Route path="system" element={<SystemPage />} />
          <Route path="settings" element={<SettingsPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
