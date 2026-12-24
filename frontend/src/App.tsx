import React, { Suspense, lazy } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { TelemetryProvider } from './context/TelemetryContext';
import { AppLayout } from './layouts/AppLayout';
import { LoginPage } from './pages/LoginPage';

// Route-based code splitting for fast initial load
const OverviewPage = lazy(() => import('./pages/OverviewPage').then((m) => ({ default: m.OverviewPage })));
const DigitalTwinPage = lazy(() => import('./pages/DigitalTwinPage').then((m) => ({ default: m.DigitalTwinPage })));
const EquipmentMonitoringPage = lazy(() =>
  import('./pages/EquipmentMonitoringPage').then((m) => ({ default: m.EquipmentMonitoringPage }))
);
const VirtualEcuPage = lazy(() => import('./pages/VirtualEcuPage').then((m) => ({ default: m.VirtualEcuPage })));
const CanAnalyzerPage = lazy(() => import('./pages/CanAnalyzerPage').then((m) => ({ default: m.CanAnalyzerPage })));
const AiDiagnosticsPage = lazy(() =>
  import('./pages/AiDiagnosticsPage').then((m) => ({ default: m.AiDiagnosticsPage }))
);
const PredictiveMaintenancePage = lazy(() =>
  import('./pages/PredictiveMaintenancePage').then((m) => ({ default: m.PredictiveMaintenancePage }))
);
const AutomatedTestingPage = lazy(() =>
  import('./pages/AutomatedTestingPage').then((m) => ({ default: m.AutomatedTestingPage }))
);
const FaultInjectionPage = lazy(() =>
  import('./pages/FaultInjectionPage').then((m) => ({ default: m.FaultInjectionPage }))
);
const ReportsPage = lazy(() => import('./pages/ReportsPage').then((m) => ({ default: m.ReportsPage })));
const SettingsPage = lazy(() => import('./pages/SettingsPage').then((m) => ({ default: m.SettingsPage })));

const PageLoader: React.FC = () => (
  <div className="flex h-64 items-center justify-center text-xs font-mono text-[#00D1FF]">
    Loading engineering module...
  </div>
);

const AppRoutes: React.FC = () => {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#0B0F14] text-sm text-[#00D1FF]">
        Initializing TWINX Platform...
      </div>
    );
  }

  if (!user) {
    return <LoginPage />;
  }

  return (
    <TelemetryProvider>
      <Suspense fallback={<PageLoader />}>
        <Routes>
          <Route element={<AppLayout />}>
            <Route path="/" element={<OverviewPage />} />
            <Route path="/digital-twin" element={<DigitalTwinPage />} />
            <Route path="/monitoring" element={<EquipmentMonitoringPage />} />
            <Route path="/virtual-ecu" element={<VirtualEcuPage />} />
            <Route path="/can-analyzer" element={<CanAnalyzerPage />} />
            <Route path="/ai-diagnostics" element={<AiDiagnosticsPage />} />
            <Route path="/maintenance" element={<PredictiveMaintenancePage />} />
            <Route path="/testing" element={<AutomatedTestingPage />} />
            <Route path="/fault-injection" element={<FaultInjectionPage />} />
            <Route path="/reports" element={<ReportsPage />} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </Suspense>
    </TelemetryProvider>
  );
};

export function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
