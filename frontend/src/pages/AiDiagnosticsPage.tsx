import React, { useEffect, useState } from 'react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from 'recharts';
import { BrainCircuit } from 'lucide-react';
import { api } from '../services/api';
import { AnomalyEvent } from '../types';
import { fmtTime, KpiCard, PageHeader, StatusBadge } from '../components/ui';

export const AiDiagnosticsPage: React.FC = () => {
  const [metrics, setMetrics] = useState<any>(null);
  const [anomalies, setAnomalies] = useState<AnomalyEvent[]>([]);

  const load = async () => {
    try {
      const [mRes, aRes] = await Promise.all([
        api.get('/ai/model-metrics'),
        api.get<AnomalyEvent[]>('/ai/anomalies?limit=60'),
      ]);
      setMetrics(mRes.data);
      setAnomalies(aRes.data);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    load();
    const t = window.setInterval(load, 5000);
    return () => window.clearInterval(t);
  }, []);

  const iso = metrics?.isolation_forest;
  const rf = metrics?.random_forest;
  const importanceData = rf?.feature_importances
    ? Object.entries(rf.feature_importances)
        .slice(0, 8)
        .map(([name, val]) => ({ name: name.replace('_', ' '), importance: Number((Number(val) * 100).toFixed(1)) }))
    : [];

  return (
    <div className="space-y-5">
      <PageHeader
        title="AI & ML Diagnostics"
        subtitle="Real Isolation Forest anomaly detection + Random Forest fault classification with evaluated metrics"
      />

      {/* Model KPIs */}
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4 xl:grid-cols-6">
        <KpiCard label="Models Loaded" value={metrics?.models_loaded ? 'YES' : 'FALLBACK'} accent={metrics?.models_loaded ? 'lime' : 'amber'} icon={<BrainCircuit className="h-4 w-4" />} />
        <KpiCard label="Dataset Rows" value={metrics?.dataset_rows ?? '—'} sub="Synthetic reproducible" accent="cyan" />
        <KpiCard label="IsoForest F1" value={iso ? `${(iso.f1_score * 100).toFixed(1)}%` : '—'} sub={`P:${iso ? (iso.precision * 100).toFixed(1) : '—'}% R:${iso ? (iso.recall * 100).toFixed(1) : '—'}%`} accent="cyan" />
        <KpiCard label="RF Weighted F1" value={rf ? `${(rf.f1_weighted * 100).toFixed(1)}%` : '—'} sub="8-class synthetic test" accent="lime" />
        <KpiCard label="Test Split Rows" value={metrics?.test_rows ?? '—'} sub="Disjoint seed=1337" accent="cyan" />
        <KpiCard label="Logged Anomalies" value={anomalies.length} accent={anomalies.length > 0 ? 'amber' : 'lime'} />
      </div>

      {metrics?.dataset_note && (
        <div className="rounded-lg border border-[#253041] bg-[#151B23] px-4 py-2 text-[11px] text-[#8B9BB0]">
          <strong className="text-slate-200">Transparency Note:</strong> {metrics.dataset_note}
        </div>
      )}

      {/* Feature Importance + Confusion Summary */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <div className="twinx-card p-4">
          <h2 className="mb-3 text-sm font-semibold text-white">Random Forest Top Feature Importances (%)</h2>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={importanceData} layout="vertical" margin={{ left: 24, right: 16 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" horizontal={false} />
                <XAxis type="number" tick={{ fill: '#64748B', fontSize: 10 }} />
                <YAxis type="category" dataKey="name" tick={{ fill: '#CBD5E1', fontSize: 10 }} width={110} />
                <Tooltip contentStyle={{ backgroundColor: '#0B0F14', border: '1px solid #253041', fontSize: 11 }} />
                <Bar dataKey="importance" fill="#00D1FF" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="twinx-card p-4">
          <h2 className="mb-3 text-sm font-semibold text-white">Isolation Forest Binary Confusion Matrix</h2>
          {iso?.confusion_matrix ? (
            <div className="grid grid-cols-3 gap-2 text-center text-xs">
              <div />
              <div className="text-[10px] uppercase text-[#8B9BB0]">Pred Normal</div>
              <div className="text-[10px] uppercase text-[#8B9BB0]">Pred Anomaly</div>
              <div className="flex items-center justify-end pr-2 text-[10px] uppercase text-[#8B9BB0]">True Normal</div>
              <div className="rounded-lg bg-[#B6FF00]/15 p-5 font-mono text-xl font-bold text-[#B6FF00]">{iso.confusion_matrix[0][0]}</div>
              <div className="rounded-lg bg-[#FFB020]/15 p-5 font-mono text-xl font-bold text-[#FFB020]">{iso.confusion_matrix[0][1]}</div>
              <div className="flex items-center justify-end pr-2 text-[10px] uppercase text-[#8B9BB0]">True Anomaly</div>
              <div className="rounded-lg bg-[#FF4D4F]/15 p-5 font-mono text-xl font-bold text-[#FF6B6B]">{iso.confusion_matrix[1][0]}</div>
              <div className="rounded-lg bg-[#00D1FF]/15 p-5 font-mono text-xl font-bold text-[#00D1FF]">{iso.confusion_matrix[1][1]}</div>
            </div>
          ) : (
            <div className="py-10 text-center text-xs text-[#8B9BB0]">Run ml/training/train_models.py to generate matrix.</div>
          )}
        </div>
      </div>

      {/* Anomaly History Table */}
      <div className="twinx-card p-4">
        <h2 className="mb-3 text-sm font-semibold text-white">Detected Anomaly Events</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-[#253041] text-[10px] uppercase text-[#8B9BB0]">
                <th className="py-2 pr-3">Timestamp</th>
                <th className="py-2 pr-3">Equip</th>
                <th className="py-2 pr-3">Predicted Class</th>
                <th className="py-2 pr-3">Score</th>
                <th className="py-2 pr-3">Severity</th>
                <th className="py-2">Explanation</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#253041]/50">
              {anomalies.map((a) => (
                <tr key={a.id} className="hover:bg-[#1C2430]">
                  <td className="whitespace-nowrap py-2 pr-3 font-mono text-[11px] text-[#8B9BB0]">{fmtTime(a.detected_at)}</td>
                  <td className="py-2 pr-3 font-mono text-[#00D1FF]">#{a.equipment_id}</td>
                  <td className="py-2 pr-3 font-semibold text-slate-200">{a.predicted_fault_category}</td>
                  <td className="py-2 pr-3 font-mono text-[#FFB020]">{a.anomaly_score.toFixed(3)}</td>
                  <td className="py-2 pr-3"><StatusBadge status={a.severity} /></td>
                  <td className="py-2 text-[11px] text-slate-300">{a.explanation}</td>
                </tr>
              ))}
              {anomalies.length === 0 && (
                <tr><td colSpan={6} className="py-6 text-center text-[#8B9BB0]">No anomalies detected yet. Inject a fault or trigger a scenario to evaluate live ML inference.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
