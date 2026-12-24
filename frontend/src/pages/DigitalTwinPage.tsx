import React, { useState } from 'react';
import { Pause, Play, RotateCcw, Square, Zap } from 'lucide-react';
import { useTelemetry } from '../context/TelemetryContext';
import { api } from '../services/api';
import { HealthBar, LiveLineChart, PageHeader, StatusBadge } from '../components/ui';

export const DigitalTwinPage: React.FC = () => {
  const { equipment, simulations, liveHistory, refreshEquipment } = useTelemetry();
  const [selectedId, setSelectedId] = useState<number>(0);
  const [speed, setSpeed] = useState<number>(1.0);
  const [msg, setMsg] = useState<string | null>(null);

  const activeEq = equipment.find((e) => e.id === selectedId) || equipment[0];
  const sim = simulations.find((s) => s.equipment_id === activeEq?.id);
  const history = activeEq ? liveHistory[activeEq.id] || [] : [];
  const params = activeEq?.current_parameters || {};

  const action = async (endpoint: string, body: any, label: string) => {
    try {
      await api.post(endpoint, body);
      setMsg(label);
      await refreshEquipment();
    } catch (err: any) {
      setMsg(err?.response?.data?.detail || 'Action failed');
    }
  };

  if (!activeEq) {
    return <div className="twinx-card p-8 text-center text-xs text-[#8B9BB0]">Loading digital twins...</div>;
  }

  const sensorCards = [
    { label: 'Temperature', value: params.temperature, unit: '°C', color: '#00D1FF' },
    { label: 'Vibration', value: params.vibration, unit: 'mm/s', color: '#B6FF00' },
    { label: 'Voltage', value: params.voltage, unit: 'V', color: '#FFB020' },
    { label: 'Current', value: params.current, unit: 'A', color: '#38BDF8' },
    { label: 'RPM', value: params.rpm, unit: 'RPM', color: '#A78BFA' },
    { label: 'Pressure', value: params.pressure, unit: 'Bar', color: '#34D399' },
    { label: 'Speed', value: params.speed, unit: 'km/h', color: '#FB7185' },
    { label: 'Battery SOC', value: params.battery_soc, unit: '%', color: '#B6FF00' },
  ];

  return (
    <div className="space-y-5">
      <PageHeader
        title="Digital Twin Console"
        subtitle="Control virtual equipment simulation state, operating mode, speed, and live sensor telemetry"
        actions={
          <select
            value={activeEq.id}
            onChange={(e) => setSelectedId(Number(e.target.value))}
            className="twinx-input w-64"
          >
            {equipment.map((eq) => (
              <option key={eq.id} value={eq.id}>
                {eq.equipment_code} — {eq.name}
              </option>
            ))}
          </select>
        }
      />

      {msg && (
        <div className="rounded-lg border border-[#00D1FF]/40 bg-[#00D1FF]/10 px-4 py-2 text-xs text-[#00D1FF]">
          {msg}
        </div>
      )}

      {/* Twin Summary + Controls */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-3">
        <div className="twinx-card p-5 xl:col-span-2">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <div className="flex items-center gap-2">
                <span className="font-mono text-sm font-bold text-[#00D1FF]">{activeEq.equipment_code}</span>
                <StatusBadge status={activeEq.status} />
                <StatusBadge status={sim?.state || 'stopped'} />
                <StatusBadge status={sim?.mode || 'normal'} />
              </div>
              <h2 className="mt-1 text-lg font-bold text-white">{activeEq.name}</h2>
              <p className="mt-1 text-xs text-[#8B9BB0]">{activeEq.description}</p>
            </div>
            <div className="text-right font-mono text-xs text-[#8B9BB0]">
              <div>Ticks: <span className="text-white">{sim?.ticks_executed ?? 0}</span></div>
              <div>Hours: <span className="text-white">{activeEq.operating_hours.toFixed(2)} h</span></div>
              <div>Category: <span className="uppercase text-[#00D1FF]">{activeEq.category}</span></div>
            </div>
          </div>

          <div className="mt-4">
            <div className="mb-1 text-[11px] uppercase tracking-wider text-[#8B9BB0]">Equipment Health Index</div>
            <HealthBar score={activeEq.health_score} />
          </div>

          <div className="mt-4 flex flex-wrap items-center gap-2">
            <button onClick={() => action('/simulation/start', { equipment_id: activeEq.id, speed }, 'Simulation started')} className="twinx-btn-primary">
              <Play className="h-3.5 w-3.5" /> Start
            </button>
            <button onClick={() => action('/simulation/pause', { equipment_id: activeEq.id }, 'Simulation paused')} className="twinx-btn-secondary">
              <Pause className="h-3.5 w-3.5" /> Pause
            </button>
            <button onClick={() => action('/simulation/resume', { equipment_id: activeEq.id, speed }, 'Simulation resumed')} className="twinx-btn-secondary">
              <Play className="h-3.5 w-3.5" /> Resume
            </button>
            <button onClick={() => action('/simulation/stop', { equipment_id: activeEq.id }, 'Simulation stopped')} className="twinx-btn-secondary">
              <Square className="h-3.5 w-3.5" /> Stop
            </button>
            <button onClick={() => action('/simulation/reset', { equipment_id: activeEq.id }, 'Simulation & faults reset to nominal')} className="twinx-btn-secondary">
              <RotateCcw className="h-3.5 w-3.5" /> Reset Nominal
            </button>
          </div>
        </div>

        <div className="twinx-card p-5 space-y-4">
          <h3 className="text-sm font-semibold text-white">Simulation Parameters</h3>
          <div>
            <div className="flex justify-between text-xs text-[#8B9BB0]">
              <span>Simulation Speed</span>
              <span className="font-mono text-[#00D1FF]">{speed.toFixed(1)}x</span>
            </div>
            <input
              type="range"
              min={0.5}
              max={5}
              step={0.5}
              value={speed}
              onChange={(e) => setSpeed(Number(e.target.value))}
              className="mt-2 w-full accent-[#00D1FF]"
            />
            <button
              onClick={() => action('/simulation/configure', { equipment_id: activeEq.id, speed }, `Speed updated to ${speed}x`)}
              className="twinx-btn-secondary mt-2 w-full"
            >
              Apply Speed
            </button>
          </div>
          <div>
            <div className="mb-1.5 text-xs text-[#8B9BB0]">Operating Mode</div>
            <div className="grid grid-cols-3 gap-2">
              {(['normal', 'warning', 'fault'] as const).map((m) => (
                <button
                  key={m}
                  onClick={() => action('/simulation/configure', { equipment_id: activeEq.id, mode: m }, `Switched to ${m} mode`)}
                  className={`rounded-lg border px-2 py-1.5 text-[11px] font-semibold uppercase transition ${
                    sim?.mode === m
                      ? 'border-[#00D1FF] bg-[#00D1FF]/15 text-[#00D1FF]'
                      : 'border-[#253041] bg-[#0B0F14] text-slate-400 hover:text-white'
                  }`}
                >
                  {m}
                </button>
              ))}
            </div>
          </div>
          <div>
            <div className="mb-1.5 text-xs text-[#8B9BB0]">Quick Fault Trigger</div>
            <button
              onClick={() =>
                action(
                  '/faults/inject',
                  { equipment_id: activeEq.id, fault_type: 'high_temperature', severity: 0.9 },
                  'Injected high temperature fault'
                )
              }
              className="twinx-btn-danger w-full"
            >
              <Zap className="h-3.5 w-3.5" /> Inject Thermal Fault
            </button>
          </div>
        </div>
      </div>

      {/* Live Sensor Readouts */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 xl:grid-cols-8">
        {sensorCards.map((s) => (
          <div key={s.label} className="twinx-card p-3.5">
            <div className="text-[10px] uppercase tracking-wider text-[#8B9BB0]">{s.label}</div>
            <div className="mt-1.5 font-mono text-lg font-bold" style={{ color: s.value != null ? s.color : '#FF4D4F' }}>
              {s.value != null ? Number(s.value).toFixed(1) : 'DISC'}
            </div>
            <div className="text-[10px] text-[#64748B]">{s.unit}</div>
          </div>
        ))}
      </div>

      {/* Live Charts */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <LiveLineChart title="Live Temperature" unit="°C" data={history} dataKey="temperature" color="#00D1FF" height={220} />
        <LiveLineChart title="Live Vibration" unit="mm/s" data={history} dataKey="vibration" color="#B6FF00" height={220} />
      </div>
    </div>
  );
};
