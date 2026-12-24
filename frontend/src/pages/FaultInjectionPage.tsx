import React, { useEffect, useState } from 'react';
import { RotateCcw, Zap } from 'lucide-react';
import { useTelemetry } from '../context/TelemetryContext';
import { api } from '../services/api';
import { FaultInjectionRecord } from '../types';
import { fmtTime, PageHeader, StatusBadge } from '../components/ui';

const FAULT_TYPES = [
  { id: 'high_temperature', label: 'High Temperature / Thermal Runaway', desc: 'Ramps thermal load above critical limit (triggers P0217)' },
  { id: 'excessive_vibration', label: 'Excessive Vibration / Bearing Wear', desc: 'Injects harmonic spikes and bearing oscillation (C1201 / P0300)' },
  { id: 'low_voltage', label: 'Low Supply Voltage Rail', desc: 'Drops supply rail below critical threshold (triggers P0562)' },
  { id: 'high_current', label: 'High Over-Current Draw', desc: 'Drives excessive current load and heating (triggers B2100)' },
  { id: 'abnormal_rpm', label: 'Abnormal RPM Overspeed', desc: 'Pushes rotor/engine speed beyond regulation limit (P1500)' },
  { id: 'sensor_disconnect', label: 'Sensor Open-Circuit Disconnection', desc: 'Nulls temperature sensor channel and flags P0113' },
  { id: 'can_comm_failure', label: 'CAN Communication Bus-Off', desc: 'Halts normal frames, emits error frames, flags U0100' },
  { id: 'ecu_timeout', label: 'ECU Heartbeat Timeout', desc: 'Places target virtual ECU into timeout state (P0606)' },
  { id: 'performance_degradation', label: 'Gradual Performance Degradation', desc: 'Accumulates multi-sensor wear drift over time (P1800)' },
];

export const FaultInjectionPage: React.FC = () => {
  const { equipment, refreshEquipment } = useTelemetry();
  const [selectedEqId, setSelectedEqId] = useState<number>(0);
  const [faultType, setFaultType] = useState('high_temperature');
  const [severity, setSeverity] = useState(0.9);
  const [history, setHistory] = useState<FaultInjectionRecord[]>([]);
  const [feedback, setFeedback] = useState<any>(null);
  const [busy, setBusy] = useState(false);

  const activeEqId = selectedEqId || equipment[0]?.id || 0;

  const loadHistory = async () => {
    const res = await api.get<FaultInjectionRecord[]>('/faults/history?limit=40');
    setHistory(res.data);
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const inject = async () => {
    if (!activeEqId) return;
    setBusy(true);
    try {
      const res = await api.post('/faults/inject', {
        equipment_id: activeEqId,
        fault_type: faultType,
        severity,
      });
      setFeedback(res.data.simulation_update);
      await Promise.all([loadHistory(), refreshEquipment()]);
    } finally {
      setBusy(false);
    }
  };

  const resetAll = async (eqId?: number) => {
    setBusy(true);
    try {
      await api.post('/faults/reset', eqId ? { equipment_id: eqId } : {});
      setFeedback(null);
      await Promise.all([loadHistory(), refreshEquipment()]);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="Fault Injection Engine"
        subtitle="Inject controlled software faults to verify end-to-end telemetry, diagnostics, DTCs, and ML anomaly detection"
        actions={
          <button onClick={() => resetAll()} disabled={busy} className="twinx-btn-secondary">
            <RotateCcw className="h-3.5 w-3.5" /> Reset All Equipment
          </button>
        }
      />

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-3">
        <div className="twinx-card p-5 space-y-4 xl:col-span-2">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-[10px] uppercase text-[#8B9BB0]">Target Digital Twin</label>
              <select value={activeEqId} onChange={(e) => setSelectedEqId(Number(e.target.value))} className="twinx-input">
                {equipment.map((eq) => (
                  <option key={eq.id} value={eq.id}>{eq.equipment_code} — {eq.name}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-[10px] uppercase text-[#8B9BB0]">Fault Severity ({Math.round(severity * 100)}%)</label>
              <input type="range" min={0.2} max={1.0} step={0.05} value={severity} onChange={(e) => setSeverity(Number(e.target.value))} className="mt-2.5 w-full accent-[#FF4D4F]" />
            </div>
          </div>

          <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
            {FAULT_TYPES.map((ft) => (
              <button
                key={ft.id}
                onClick={() => setFaultType(ft.id)}
                className={`rounded-lg border p-2.5 text-left transition ${
                  faultType === ft.id
                    ? 'border-[#FF4D4F] bg-[#FF4D4F]/15 text-white'
                    : 'border-[#253041] bg-[#0B0F14] text-slate-300 hover:border-slate-500'
                }`}
              >
                <div className="text-xs font-semibold">{ft.label}</div>
                <div className="mt-0.5 text-[10px] text-[#8B9BB0]">{ft.desc}</div>
              </button>
            ))}
          </div>

          <div className="flex flex-wrap gap-2">
            <button onClick={inject} disabled={busy} className="twinx-btn-danger">
              <Zap className="h-3.5 w-3.5" /> {busy ? 'Injecting...' : 'Inject Fault Now'}
            </button>
            <button onClick={() => resetAll(activeEqId)} disabled={busy} className="twinx-btn-secondary">
              <RotateCcw className="h-3.5 w-3.5" /> Reset Selected Twin
            </button>
          </div>
        </div>

        <div className="twinx-card p-5 space-y-3">
          <h3 className="text-sm font-semibold text-white">Last Injection Response</h3>
          {feedback ? (
            <div className="space-y-2 text-xs">
              <div className="flex justify-between"><span className="text-[#8B9BB0]">Status</span><StatusBadge status={feedback.status} /></div>
              <div className="flex justify-between"><span className="text-[#8B9BB0]">Health Score</span><span className="font-mono font-bold text-[#FF6B6B]">{feedback.health_score}%</span></div>
              <div className="flex justify-between"><span className="text-[#8B9BB0]">AI Predicted Class</span><span className="font-mono text-[#00D1FF]">{feedback.ai_prediction?.category}</span></div>
              <div className="flex justify-between"><span className="text-[#8B9BB0]">Anomaly Score</span><span className="font-mono text-[#FFB020]">{feedback.ai_prediction?.score}</span></div>
              <div className="flex justify-between"><span className="text-[#8B9BB0]">Triggered DTCs</span><span className="font-mono text-[#FF6B6B]">{(feedback.triggered_dtcs || []).join(', ') || 'Pending'}</span></div>
            </div>
          ) : (
            <div className="rounded-lg bg-[#0B0F14] p-6 text-center text-xs text-[#8B9BB0]">
              Inject a fault to inspect real-time simulation, DTC, and AI responses.
            </div>
          )}
        </div>
      </div>

      <div className="twinx-card p-4">
        <h2 className="mb-3 text-sm font-semibold text-white">Fault Injection History</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-[#253041] text-[10px] uppercase text-[#8B9BB0]">
                <th className="py-2 pr-3">Injected At</th>
                <th className="py-2 pr-3">Equipment</th>
                <th className="py-2 pr-3">Fault Type</th>
                <th className="py-2 pr-3">Severity</th>
                <th className="py-2 pr-3">State</th>
                <th className="py-2">Actor</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#253041]/50">
              {history.map((h) => (
                <tr key={h.id}>
                  <td className="py-2 pr-3 font-mono text-[11px] text-[#8B9BB0]">{fmtTime(h.injected_at)}</td>
                  <td className="py-2 pr-3 font-mono text-[#00D1FF]">#{h.equipment_id}</td>
                  <td className="py-2 pr-3 font-mono font-semibold text-slate-200">{h.fault_type}</td>
                  <td className="py-2 pr-3 font-mono text-[#FFB020]">{Math.round(h.severity * 100)}%</td>
                  <td className="py-2 pr-3"><StatusBadge status={h.active ? 'active' : 'cleared'} /></td>
                  <td className="py-2 text-[#8B9BB0]">{h.injected_by}</td>
                </tr>
              ))}
              {history.length === 0 && (
                <tr><td colSpan={6} className="py-6 text-center text-[#8B9BB0]">No faults injected yet.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
