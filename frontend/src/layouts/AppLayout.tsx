import React, { useState } from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import {
  Activity,
  BrainCircuit,
  Cpu,
  FileBarChart,
  FlaskConical,
  Gauge,
  LayoutDashboard,
  LogOut,
  Menu,
  Radio,
  Settings,
  ShieldAlert,
  Wrench,
  X,
  Zap,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useTelemetry } from '../context/TelemetryContext';

const navItems = [
  { to: '/', label: 'Overview', icon: LayoutDashboard, end: true },
  { to: '/digital-twin', label: 'Digital Twin', icon: Cpu },
  { to: '/monitoring', label: 'Equipment Monitoring', icon: Activity },
  { to: '/virtual-ecu', label: 'Virtual ECU Lab', icon: Gauge },
  { to: '/can-analyzer', label: 'CAN Analyzer', icon: Radio },
  { to: '/ai-diagnostics', label: 'AI Diagnostics', icon: BrainCircuit },
  { to: '/maintenance', label: 'Predictive Maintenance', icon: Wrench },
  { to: '/testing', label: 'Automated Testing', icon: FlaskConical },
  { to: '/fault-injection', label: 'Fault Injection', icon: Zap },
  { to: '/reports', label: 'Reports', icon: FileBarChart },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export const AppLayout: React.FC = () => {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const { user, logout } = useAuth();
  const { wsConnected, equipment } = useTelemetry();
  const criticalCount = equipment.filter((e) => e.status === 'critical').length;

  return (
    <div className="flex min-h-screen bg-[#0B0F14] text-slate-100">
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/60 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-60 flex-col border-r border-[#253041] bg-[#0E1319] transition-transform duration-200 lg:static lg:translate-x-0 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex h-14 items-center justify-between border-b border-[#253041] px-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#00D1FF]/15 ring-1 ring-[#00D1FF]/40">
              <Cpu className="h-4 w-4 text-[#00D1FF]" />
            </div>
            <div>
              <div className="text-sm font-bold tracking-wider text-white">
                TWIN<span className="text-[#00D1FF]">X</span>
              </div>
              <div className="text-[9px] font-medium uppercase tracking-widest text-[#8B9BB0]">
                Digital Twin OS
              </div>
            </div>
          </div>
          <button className="lg:hidden text-slate-400" onClick={() => setSidebarOpen(false)}>
            <X className="h-4 w-4" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto px-2.5 py-3 space-y-0.5">
          {navItems.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-2.5 rounded-lg px-3 py-2 text-xs font-medium transition ${
                  isActive
                    ? 'bg-[#00D1FF]/12 text-[#00D1FF] ring-1 ring-[#00D1FF]/25'
                    : 'text-[#8B9BB0] hover:bg-[#151B23] hover:text-slate-100'
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span className="truncate">{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="border-t border-[#253041] p-3">
          <div className="mb-2.5 rounded-lg bg-[#151B23] px-3 py-2 text-[10px] text-[#8B9BB0]">
            <div className="flex items-center gap-1.5 font-semibold text-slate-200">
              <span
                className={`h-2 w-2 rounded-full ${
                  wsConnected ? 'bg-[#B6FF00] animate-pulse' : 'bg-[#FF4D4F]'
                }`}
              />
              {wsConnected ? 'LIVE TELEMETRY STREAM' : 'STREAM RECONNECTING'}
            </div>
            <div className="mt-0.5 text-[10px] text-[#64748B]">Software Simulation Mode</div>
          </div>
          {user && (
            <div className="flex items-center justify-between gap-2 px-1">
              <div className="min-w-0">
                <div className="truncate text-xs font-medium text-slate-200">{user.full_name}</div>
                <div className="truncate text-[10px] uppercase text-[#00D1FF]">{user.role}</div>
              </div>
              <button
                onClick={logout}
                title="Sign out"
                className="rounded-lg p-1.5 text-[#8B9BB0] hover:bg-[#151B23] hover:text-[#FF6B6B]"
              >
                <LogOut className="h-4 w-4" />
              </button>
            </div>
          )}
        </div>
      </aside>

      {/* Main content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex h-14 items-center justify-between border-b border-[#253041] bg-[#0B0F14]/90 px-4 backdrop-blur lg:px-6">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg border border-[#253041] p-1.5 text-slate-300 lg:hidden"
            >
              <Menu className="h-4 w-4" />
            </button>
            <div className="hidden items-center gap-2 text-xs text-[#8B9BB0] sm:flex">
              <span className="rounded bg-[#151B23] px-2 py-0.5 font-mono text-[10px] text-[#00D1FF]">
                SIM-ONLY
              </span>
              <span>Automotive ECU &amp; Industrial Predictive Diagnostics Platform</span>
            </div>
          </div>
          <div className="flex items-center gap-3">
            {criticalCount > 0 && (
              <div className="flex items-center gap-1.5 rounded-full border border-[#FF4D4F]/40 bg-[#FF4D4F]/15 px-2.5 py-1 text-[11px] font-semibold text-[#FF6B6B]">
                <ShieldAlert className="h-3.5 w-3.5" />
                {criticalCount} Critical Twin{criticalCount > 1 ? 's' : ''}
              </div>
            )}
            <div className="flex items-center gap-1.5 text-[11px] font-mono text-[#8B9BB0]">
              <span className={`h-2 w-2 rounded-full ${wsConnected ? 'bg-[#B6FF00]' : 'bg-[#FFB020]'}`} />
              {wsConnected ? 'WS LIVE' : 'SYNC'}
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
