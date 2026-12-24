import React, { useEffect, useState } from 'react';
import { CheckCircle2, RefreshCw } from 'lucide-react';
import { useTelemetry } from '../context/TelemetryContext';
import { api } from '../services/api';
import { MaintenanceRecord } from '../types';
import { fmtTime, HealthBar, PageHeader, StatusBadge } from '../components/ui';

export const PredictiveMaintenancePage: React.FC = () => {
  const { equipment } = useTelemetry();
  const [records, setRecords] = useState<MaintenanceRecord[]>([]);
  const [history, setHistory] = useState<MaintenanceRecord[]>([]);
  const [busyId, setBusyId] = useState<number | null>(null);

  const load = async () => {
    try {
      const [rRes, hRes] = await Promise.all([
        api.get<MaintenanceRecord[]>('/maintenance'),
        api.get<MaintenanceRecord[]>('/maintenance/history?limit=40'),
      ]);
      setRecords(rRes.data);
      setHistory(hRes.data);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    load();
  }, []);

  const refreshOne = async (eqId: number) => {
    setBusyId(eqId);
    try {
      await api.post('/maintenance/recommend', { equipment_id: eqId });
      await load();
    } finally {
      setBusyId(null);
    }
  };

  const resolve = async (recId: number) => {
    await api.post(`/maintenance/${recId}/resolve`);
    await load();
  };

  const eqName = (id: number) => {
    const e = equipment.find((x) => x.id === id);
    return e ? `${e.equipment_code} — ${e.name}` : `Equipment #${id}`;
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="Predictive Maintenance"
        subtitle="Explainable health scoring, risk prioritization, and heuristic maintenance windows (not certified RUL)"
        actions={
          <button onClick={load} className="twinx-btn-secondary">
            <RefreshCw className="h-3.5 w-3.5" /> Refresh Assessments
          </button>
        }
      />

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {records.map((r) => (
          <div key={r.id} className="twinx-card p-5 space-y-3">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div>
                <div className="text-xs font-bold text-[#00D1FF]">{eqName(r.equipment_id)}</div>
                <div className="mt-1 flex items-center gap-2">
                  <StatusBadge status={r.status} />
                  <span className="text-[11px] text-[#8B9BB0]">Priority: <strong className="uppercase text-slate-200">{r.priority}</strong></span>
                  <span className="text-[11px] text-[#8B9BB0]">Risk: <strong className="uppercase text-slate-200">{r.risk_level}</strong></span>
                </div>
              </div>
              <div className="text-right">
                <div className="text-[10px] uppercase text-[#8B9BB0]">Maintenance Window</div>
                <div className="font-mono text-xs font-semibold text-white">{r.predicted_window}</div>
              </div>
            </div>

            <HealthBar score={r.health_score} />

            <div className="rounded-lg border border-[#253041] bg-[#0B0F14] p-3 text-xs text-slate-200">
              {r.recommendation}
            </div>

            <div className="space-y-1">
              <div className="text-[10px] uppercase tracking-wider text-[#8B9BB0]">Contributing Engineering Factors</div>
              <ul className="list-disc pl-4 text-[11px] text-slate-300 space-y-0.5">
                {(r.contributing_factors || []).map((f, i) => (
                  <li key={i}>{f}</li>
                ))}
              </ul>
            </div>

            <div className="flex items-center justify-between pt-1">
              <span className="text-[10px] text-[#64748B]">Assessed {fmtTime(r.created_at)}</span>
              <div className="flex gap-2">
                {!r.resolved && r.status !== 'healthy' && (
                  <button onClick={() => resolve(r.id)} className="twinx-btn-secondary">
                    <CheckCircle2 className="h-3.5 w-3.5 text-[#B6FF00]" /> Mark Resolved
                  </button>
                )}
                <button
                  onClick={() => refreshOne(r.equipment_id)}
                  disabled={busyId === r.equipment_id}
                  className="twinx-btn-primary"
                >
                  <RefreshCw className="h-3.5 w-3.5" /> Re-evaluate
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>

      <div className="twinx-card p-4">
        <h2 className="mb-3 text-sm font-semibold text-white">Assessment History</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-[#253041] text-[10px] uppercase text-[#8B9BB0]">
                <th className="py-2 pr-3">Timestamp</th>
                <th className="py-2 pr-3">Equipment</th>
                <th className="py-2 pr-3">Health</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2 pr-3">Priority</th>
                <th className="py-2">Window</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#253041]/50">
              {history.map((h) => (
                <tr key={h.id}>
                  <td className="py-2 pr-3 font-mono text-[11px] text-[#8B9BB0]">{fmtTime(h.created_at)}</td>
                  <td className="py-2 pr-3 text-slate-200">{eqName(h.equipment_id)}</td>
                  <td className="py-2 pr-3 font-mono text-[#00D1FF]">{h.health_score.toFixed(1)}%</td>
                  <td className="py-2 pr-3"><StatusBadge status={h.status} /></td>
                  <td className="py-2 pr-3 uppercase text-[10px] text-slate-300">{h.priority}</td>
                  <td className="py-2 text-slate-300">{h.predicted_window}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
