import { useEffect } from 'react';
import { Navigate, Route, Routes } from 'react-router-dom';

import { AdminLayout } from './components/layout/AdminLayout';
import { AdminGate } from './components/auth/AdminGate';
import { RequirePerm } from './components/auth/RequirePerm';
import { AiApi } from './pages/AiApi';
import { Dashboard } from './pages/Dashboard';
import { Forbidden } from './pages/Forbidden';
import { Gamification } from './pages/Gamification';
import { Login } from './pages/Login';
import { Roles } from './pages/Roles';
import { Users } from './pages/Users';
import { AiFeedback } from './pages/AiFeedback';
import { Moderation } from './pages/Moderation';
import { Reports } from './pages/Reports';
import { SpeciesCatalogue } from './pages/SpeciesCatalogue';
import { useAuthStore } from './store/authStore';

export default function App() {
  const hydrate = useAuthStore((s) => s.hydrate);

  useEffect(() => {
    hydrate();
  }, [hydrate]);

  return (
    <Routes>
      <Route path="/login" element={<Login />} />

      {/* Admin area — each route declares the permission it requires */}
      <Route element={<AdminGate />}>
        <Route element={<AdminLayout />}>
          <Route path="/403" element={<Forbidden />} />

          <Route
            path="/"
            element={
              <RequirePerm perm="dashboard.view">
                <Dashboard />
              </RequirePerm>
            }
          />
          <Route
            path="/users"
            element={
              <RequirePerm perm="users.view">
                <Users />
              </RequirePerm>
            }
          />
          <Route
            path="/challenges"
            element={<Navigate to="/gamification" replace />}
          />
          <Route
            path="/roles"
            element={
              <RequirePerm perm="roles.manage">
                <Roles />
              </RequirePerm>
            }
          />
          <Route
            path="/gamification"
            element={
              <RequirePerm perm="gamification.manage">
                <Gamification />
              </RequirePerm>
            }
          />
          <Route
            path="/ai-api"
            element={
              <RequirePerm perm="ai.quota">
                <AiApi />
              </RequirePerm>
            }
          />
          <Route
            path="/moderation"
            element={
              <RequirePerm perm="moderation.review">
                <Moderation />
              </RequirePerm>
            }
          />
          <Route
            path="/reports"
            element={
              <RequirePerm perm="reports.view">
                <Reports />
              </RequirePerm>
            }
          />
          <Route
            path="/species"
            element={
              <RequirePerm perm="species.view">
                <SpeciesCatalogue />
              </RequirePerm>
            }
          />
          <Route
            path="/ai-feedback"
            element={
              <RequirePerm perm="aiFeedback.review">
                <AiFeedback />
              </RequirePerm>
            }
          />
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
