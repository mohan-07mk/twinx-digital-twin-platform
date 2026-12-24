import React, { useEffect, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  BrainCircuit,
  Cpu,
  Gauge,
  Play,
  ShieldCheck,
  Wrench,
} from 'lucide-react';
import { useTelemetry } from '../context/TelemetryContext';
import { api } from '../services/api';
import {
  fmtTime,
  HealthBar,
  KpiCard,
  LiveLineChart,
  PageHeader,
  StatusBadge,
} from '../components/ui';
import { Scenario } from '../types';

export const OverviewPage: React.FC = () => {
  const { equipment, liveHistory, simulations, refreshEquipment } = useTelemetry();
  const [overview, setOverview] = useState<any>(null);
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [selectedEqId, setSelectedEqId] = useState<number | null>(null);
  const [triggering, setTriggering] = useState<string | null>(null);
  const [banner, setBanner] = useState<string | null>(null);

  const loadOverview = async () => {
    try {
      const [ovRes, scRes] = await Promise.all([
        api.get('/overview'),
        api.get<Scenario[]>('/simulation/scenarios'),
      ]);
      setOverview(ovRes.data);
      setScenarios(scRes.data);
    } catch {
      // handled silently
    }
  };

  useEffect(() => {
    loadOverview();
    const timer = window.setInterval(loadOverview, 4000);
    return () => window.clearInterval(timer);
  }, []);

  useEffect(() => {
    if (!selectedEqId && equipment.length > 0) {
      setSelectedEqId(equipment[0].id);
    }
  }, [equipment, selectedEqId]);

  const handleScenario = async (scenarioId: string) => {
    setTriggering(scenarioId);
    setBanner(null);
    try {
      const res = await api.post('/simulation/scenarios/trigger', { scenario_id: scenarioId });
      setSelectedEqId(res.data.equipment_id);
      setBanner(`Triggered "${res.data.scenario.name}" — telemetry, diagnostics & AI updated.`);
      await Promise.all([refreshEquipment(), loadOverview()]);
    } catch (err: any) {
      setBanner(err?.response?.data?.detail || 'Failed to trigger scenario');
    } finally {
      setTriggering(null);
    }
  };

  const kpis = overview?.kpis || {
    total_equipment: equipment.length,
    online_equipment: equipment.filter((e) => e.status !== 'offline').length,
    critical_alerts: 0,
    average_health_score: equipment.length
      ? (equipment.reduce((a, b) => a + b.health_score, 0) / equipment.length).toFixed(1)
      : 100,
    active_simulations: simulations.filter((s) => s.state === 'running').length,
    total_anomalies: 0,
    pending_maintenance: 0,
    active_dtcs: 0,
  };

  const activeEq = equipment.find((e) => e.id === selectedEqId) || equipment[0];
  const chartData = activeEq ? liveHistory[activeEq.id] || [] : [];

  return (
    <div className="space-y-5">
      <PageHeader
        title="Command Overview"
        subtitle="Real-time operational health across automotive ECUs and industrial digital twins"
        actions={
          <select
            value={activeEq?.id || ''}
            onChange={(e) => setSelectedEqId(Number(e.target.value))}
            className="twinx-input w-56"
          >
            {equipment.map((eq) => (
              <option key={eq.id} value={eq.id}>
                {eq.equipment_code} — {eq.name}
              </option>
            ))}
          </select>
        }
      />

      {banner && (
        <div className="rounded-lg border border-[#00D1FF]/40 bg-[#00D1FF]/10 px-4 py-2.5 text-xs text-[#00D1FF]">
          {banner}
        </div>
      )}

      {/* KPI Strip */}
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4 xl:grid-cols-8">
        <KpiCard label="Total Twins" value={kpis.total_equipment} accent="cyan" icon={<Cpu className="h-4 w-4" />} />
        <KpiCard label="Online" value={kpis.online_equipment} accent="lime" icon={<Activity className="h-4 w-4" />} />
        <KpiCard label="Critical Alerts" value={kpis.critical_alerts} accent={kpis.critical_alerts > 0 ? 'red' : 'lime'} icon={<AlertTriangle className="h-4 w-4" />} />
        <KpiCard label="Avg Health" value={`${kpis.average_health_score}%`} accent={kpis.average_health_score >= 80 ? 'lime' : kpis.average_health_score >= 55 ? 'amber' : 'red'} icon={<ShieldCheck className="h-4 w-4" />} />
        <KpiCard label="Active Sims" value={kpis.active_simulations} accent="cyan" icon={<Play className="h-4 w-4" />} />
        <KpiCard label="Anomalies" value={kpis.total_anomalies} accent={kpis.total_anomalies > 0 ? 'amber' : 'cyan'} icon={<BrainCircuit className="h-4 w-4" />} />
        <KpiCard label="Pending Maint." value={kpis.pending_maintenance} accent={kpis.pending_maintenance > 0 ? 'amber' : 'lime'} icon={<Wrench className="h-4 w-4" />} />
        <KpiCard label="Active DTCs" value={kpis.active_dtcs} accent={kpis.active_dtcs > 0 ? 'red' : 'lime'} icon={<Gauge className="h-4 w-4" />} />
      </div>

      {/* Live Charts */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2 xl:grid-cols-3">
        <LiveLineChart title={`Temperature (${activeEq?.equipment_code || ''})`} unit="°C" data={chartData} dataKey="temperature" color="#00D1FF" />
        <LiveLineChart title={`Vibration (${activeEq?.equipment_code || ''})`} unit="mm/s" data={chartData} dataKey="vibration" color="#B6FF00" />
        <LiveLineChart title={`Voltage (${activeEq?.equipment_code || ''})`} unit="V" data={chartData} dataKey="voltage" color="#FFB020" />
        <LiveLineChart title={`Current (${activeEq?.equipment_code || ''})`} unit="A" data={chartData} dataKey="current" color="#38BDF8" />
        <LiveLineChart title={`RPM (${activeEq?.equipment_code || ''})`} unit="RPM" data={chartData} dataKey="rpm" color="#A78BFA" />
        <LiveLineChart title={`Health Trend (${activeEq?.equipment_code || ''})`} unit="%" data={chartData} dataKey="health_score" color="#10B981" />
      </div>

      {/* Fleet + Scenarios */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-3">
        <div className="twinx-card p-4 xl:col-span-2">
          <h2 className="mb-3 text-sm font-semibold text-white">Active Digital Twin Fleet</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-[#253041] text-[10px] uppercase tracking-wider text-[#8B9BB0]">
                  <th className="py-2 pr-3">Twin</th>
                  <th className="py-2 pr-3">Category</th>
                  <th className="py-2 pr-3">Status</th>
                  <th className="py-2 pr-3 w-40">Health</th>
                  <th className="py-2 pr-3">Temp</th>
                  <th className="py-2 pr-3">Vib</th>
                  <th className="py-2">Volt</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#253041]/50">
                {equipment.map((eq) => (
                  <tr
                    key={eq.id}
                    onClick={() => setSelectedEqId(eq.id)}
                    className={`cursor-pointer transition hover:bg-[#1C2430] ${eq.id === activeEq?.id ? 'bg-[#00D1FF]/5' : ''}`}
                  >
                    <td className="py-2.5 pr-3">
                      <div className="font-mono font-semibold text-[#00D1FF]">{eq.equipment_code}</div>
                      <div className="text-[11px] text-slate-300">{eq.name}</div>
                    </td>
                    <td className="py-2.5 pr-3 uppercase text-[10px] text-[#8B9BB0]">{eq.category}</td>
                    <td className="py-2.5 pr-3"><StatusBadge status={eq.status} /></td>
                    <td className="py-2.5 pr-3"><HealthBar score={eq.health_score} /></td>
                    <td className="py-2.5 pr-3 font-mono text-slate-200">
                      {eq.current_parameters?.temperature != null ? `${Number(eq.current_parameters.temperature).toFixed(1)}°C` : 'DISC'}
                    </td>
                    <td className="py-2.5 pr-3 font-mono text-slate-200">
                      {eq.current_parameters?.vibration != null ? `${Number(eq.current_parameters.vibration).toFixed(2)}` : '—'}
                    </td>
                    <td className="py-2.5 font-mono text-slate-200">
                      {eq.current_parameters?.voltage != null ? `${Number(eq.current_parameters.voltage).toFixed(1)}V` : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="twinx-card p-4">
          <h2 className="mb-3 text-sm font-semibold text-white">Latest Diagnostic Events</h2>
          <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
            {(overview?.latest_events || []).length === 0 ? (
              <div className="rounded-lg bg-[#0B0F14] p-4 text-center text-xs text-[#8B9BB0]">
                No diagnostic events yet. Trigger a scenario below to test end-to-end detection.
              </div>
            ) : (
              overview.latest_events.map((ev: any) => (
                <div key={ev.id} className="rounded-lg border border-[#253041] bg-[#0B0F14] p-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-xs font-bold text-[#00D1FF]">{ev.dtc_code}</span>
                    <StatusBadge status={ev.severity} />
                  </div>
                  <div className="mt-1 text-[11px] text-slate-300">{ev.description}</div>
                  <div className="mt-1 text-[10px] text-[#64748B]">
                    Equip #{ev.equipment_id} • {ev.status.toUpperCase()} • {fmtTime(ev.detected_at)}
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Reproducible Demo Scenarios */}
      <div className="twinx-card p-4">
        <div className="mb-3 flex items-center justify-between">
          <div>
            <h2 className="text-sm font-semibold text-white">Demonstration Scenarios (End-to-End Flow)</h2>
            <p className="text-[11px] text-[#8B9BB0]">
              Simulation → Telemetry → ML Anomaly Detection → DTC Diagnosis → Alert → Report
            </p>
          </div>
        </div>
        <div className="grid grid-cols-1 gap-2.5 md:grid-cols-2 xl:grid-cols-4">
          {scenarios.map((sc) => (
            <div key={sc.id} className="flex flex-col justify-between rounded-lg border border-[#253041] bg-[#0B0F14] p-3">
              <div>
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-[10px] text-[#00D1FF]">{sc.equipment_code}</span>
                  <StatusBadge status={sc.mode} />
                </div>
                <div className="mt-1.5 text-xs font-semibold text-slate-100">{sc.name}</div>
                <p className="mt-1 text-[11px] text-[#8B9BB0]">{sc.description}</p>
              </div>
              <button
                onClick={() => handleScenario(sc.id)}
                disabled={triggering === sc.id}
                className="twinx-btn-secondary mt-3 w-full"
              >
                <Play className="h-3 w-3" />
                {triggering === sc.id ? 'Running...' : 'Trigger Scenario'}
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
