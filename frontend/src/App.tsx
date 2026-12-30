import { useEffect, useState } from 'react';
import { AuthModal } from './components/AuthModal';
import { useSystemStatus } from './hooks/useSystemStatus';
import { AppShell, type AppTab } from './layouts/AppShell';
import { AssemblyVerificationPage } from './pages/AssemblyVerificationPage';
import { ComponentRecognitionPage } from './pages/ComponentRecognitionPage';
import { DefectDetectionPage } from './pages/DefectDetectionPage';
import { DigitalTwinPage } from './pages/DigitalTwinPage';
import { FoundationPage } from './pages/FoundationPage';
import { ModelPerformancePage } from './pages/ModelPerformancePage';
import { PredictiveMaintenancePage } from './pages/PredictiveMaintenancePage';
import { PredictiveQualityPage } from './pages/PredictiveQualityPage';
import { ProductionDashboardPage } from './pages/ProductionDashboardPage';
import { fetchMe } from './services/api';
import type { AuthUser } from './types/auth';

export function App() {
  const [activeTab, setActiveTab] = useState<AppTab>('twin');
  const [authOpen, setAuthOpen] = useState(false);
  const [user, setUser] = useState<AuthUser | null>(null);
  const { health, status, loading, error, lastChecked, refresh } = useSystemStatus();

  useEffect(() => {
    const token = localStorage.getItem('fv_token');
    if (!token) return;
    fetchMe()
      .then(setUser)
      .catch(() => localStorage.removeItem('fv_token'));
  }, []);

  const handleLogout = () => {
    localStorage.removeItem('fv_token');
    setUser(null);
  };

  return (
    <>
      <AppShell
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        connected={Boolean(health)}
        loading={loading}
        onRefresh={() => void refresh()}
        user={user}
        onOpenAuth={() => setAuthOpen(true)}
        onLogout={handleLogout}
      >
        {activeTab === 'twin' && <DigitalTwinPage />}
        {activeTab === 'analytics' && <ProductionDashboardPage />}
        {activeTab === 'models' && <ModelPerformancePage />}
        {activeTab === 'foundation' && (
          <FoundationPage
            health={health}
            status={status}
            loading={loading}
            error={error}
            lastChecked={lastChecked}
          />
        )}
        {activeTab === 'components' && <ComponentRecognitionPage />}
        {activeTab === 'assembly' && <AssemblyVerificationPage />}
        {activeTab === 'defects' && <DefectDetectionPage />}
        {activeTab === 'quality' && <PredictiveQualityPage />}
        {activeTab === 'maintenance' && <PredictiveMaintenancePage />}
      </AppShell>

      <AuthModal
        open={authOpen}
        onClose={() => setAuthOpen(false)}
        onAuthenticated={setUser}
      />
    </>
  );
}

export default App;
