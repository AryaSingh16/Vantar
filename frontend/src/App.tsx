import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import Layout from './components/Layout';
import Dashboard from './pages/Dashboard';
import Alerts from './pages/Alerts';
import Investigations from './pages/Investigations';
import Entities from './pages/Entities';
import EntityGraph from './pages/EntityGraph';
import AttackChains from './pages/AttackChains';
import Settings from './pages/Settings';
import Login from './pages/Login';

import SIEM from './pages/SIEM';

const ProtectedRoute = ({ children }: { children: React.ReactNode }) => {
  const { isAuthenticated } = useAuth();
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }
  return <>{children}</>;
};

import { LiveStreamProvider } from './context/LiveStreamContext';

function App() {
  return (
    <AuthProvider>
      <LiveStreamProvider>
        <Router>
          <Routes>
            <Route path="/login" element={<Login />} />
            <Route path="/" element={
              <ProtectedRoute>
                <Layout />
              </ProtectedRoute>
            }>
              <Route index element={<Navigate to="/dashboard" replace />} />
              <Route path="dashboard" element={<Dashboard />} />
              <Route path="alerts" element={<Alerts />} />
              <Route path="investigations" element={<Investigations />} />
              <Route path="entities" element={<Entities />} />
              <Route path="entities/:id/graph" element={<EntityGraph />} />
              <Route path="attack-chains" element={<AttackChains />} />
              <Route path="siem" element={<SIEM />} />
              <Route path="settings" element={<Settings />} />
            </Route>
          </Routes>
        </Router>
      </LiveStreamProvider>
    </AuthProvider>
  );
}

export default App;
