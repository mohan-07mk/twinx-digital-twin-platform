import React, { useEffect, useState } from 'react';
import { Download, Play } from 'lucide-react';
import { api, downloadReport } from '../services/api';
import { ECUModule, TestExecution, TestSuite } from '../types';
import { fmtTime, KpiCard, PageHeader, StatusBadge } from '../components/ui';

export const AutomatedTestingPage: React.FC = () => {
  const [suites, setSuites] = useState<TestSuite[]>([]);
  const [ecus, setEcus] = useState<ECUModule[]>([]);
  const [results, setResults] = useState<TestExecution[]>([]);
  const [selectedSuiteId, setSelectedSuiteId] = useState<number | null>(null);
  const [selectedEcuId, setSelectedEcuId] = useState<number | null>(null);
  const [running, setRunning] = useState(false);

  const load = async () => {
    const [sRes, eRes, rRes] = await Promise.all([
      api.get<TestSuite[]>('/tests'),
      api.get<ECUModule[]>('/ecu'),
      api.get<TestExecution[]>('/tests/results?limit=60'),
    ]);
    setSuites(sRes.data);
    setEcus(eRes.data);
    setResults(rRes.data);
    if (!selectedSuiteId && sRes.data.length > 0) setSelectedSuiteId(sRes.data[0].id);
    if (!selectedEcuId && eRes.data.length > 0) setSelectedEcuId(eRes.data[0].id);
  };

  useEffect(() => {
    load();
  }, []);

  const runSuite = async () => {
    if (!selectedSuiteId) return;
    setRunning(true);
    try {
      await api.post('/tests/execute', {
        suite_id: selectedSuiteId,
        ecu_id: selectedEcuId || undefined,
      });
      await load();
    } finally {
      setRunning(false);
    }
  };

  const totalExec = results.length;
  const passed = results.filter((r) => r.status === 'PASS').length;
  const failed = results.filter((r) => r.status !== 'PASS').length;
  const passRate = totalExec ? ((passed / totalExec) * 100).toFixed(1) : '0.0';
  const activeSuite = suites.find((s) => s.id === selectedSuiteId);

  return (
    <div className="space-y-5">
      <PageHeader
        title="Automated ECU Testing & Validation"
        subtitle="Software-in-the-loop automated verification across 10 automotive ECU, CAN, sensor, and diagnostic categories"
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <button onClick={() => downloadReport('tests', 'csv')} className="twinx-btn-secondary">
              <Download className="h-3.5 w-3.5" /> CSV
            </button>
            <button onClick={() => downloadReport('tests', 'pdf')} className="twinx-btn-secondary">
              <Download className="h-3.5 w-3.5" /> PDF
            </button>
          </div>
        }
      />

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <KpiCard label="Total Test Cases" value={activeSuite?.test_cases.length ?? 0} accent="cyan" />
        <KpiCard label="Passed Executions" value={passed} accent="lime" />
        <KpiCard label="Failed / Error" value={failed} accent={failed > 0 ? 'red' : 'lime'} />
        <KpiCard label="Success Rate" value={`${passRate}%`} accent={Number(passRate) >= 90 ? 'lime' : 'amber'} />
      </div>

      {/* Runner Panel */}
      <div className="twinx-card flex flex-wrap items-end gap-3 p-4">
        <div className="flex-1 min-w-[220px]">
          <label className="mb-1 block text-[10px] uppercase text-[#8B9BB0]">Test Suite</label>
          <select value={selectedSuiteId || ''} onChange={(e) => setSelectedSuiteId(Number(e.target.value))} className="twinx-input">
            {suites.map((s) => (
              <option key={s.id} value={s.id}>{s.suite_code} — {s.name}</option>
            ))}
          </select>
        </div>
        <div className="w-60">
          <label className="mb-1 block text-[10px] uppercase text-[#8B9BB0]">Target Virtual ECU</label>
          <select value={selectedEcuId || ''} onChange={(e) => setSelectedEcuId(Number(e.target.value))} className="twinx-input">
            {ecus.map((e) => (
              <option key={e.id} value={e.id}>{e.ecu_code} ({e.ecu_type})</option>
            ))}
          </select>
        </div>
        <button onClick={runSuite} disabled={running} className="twinx-btn-primary">
          <Play className="h-3.5 w-3.5" /> {running ? 'Executing Suite...' : 'Execute Test Suite'}
        </button>
      </div>

      {/* Results Table */}
      <div className="twinx-card p-4">
        <h2 className="mb-3 text-sm font-semibold text-white">Test Execution Results</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-[#253041] text-[10px] uppercase text-[#8B9BB0]">
                <th className="py-2 pr-3">Run ID</th>
                <th className="py-2 pr-3">Code</th>
                <th className="py-2 pr-3">Test Name</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2 pr-3">Expected</th>
                <th className="py-2 pr-3">Actual</th>
                <th className="py-2 pr-3">Time (ms)</th>
                <th className="py-2">Executed</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#253041]/50">
              {results.map((r) => (
                <tr key={r.id} className="hover:bg-[#1C2430]">
                  <td className="py-2 pr-3 font-mono text-[10px] text-[#8B9BB0]">{r.run_id}</td>
                  <td className="py-2 pr-3 font-mono font-bold text-[#00D1FF]">{r.test_code}</td>
                  <td className="py-2 pr-3 font-medium text-slate-200">{r.test_name}</td>
                  <td className="py-2 pr-3"><StatusBadge status={r.status} /></td>
                  <td className="py-2 pr-3 text-[11px] text-[#8B9BB0]">{r.expected_value}</td>
                  <td className="py-2 pr-3 font-mono text-[10px] text-slate-200">{r.actual_value}</td>
                  <td className="py-2 pr-3 font-mono text-[11px] text-[#B6FF00]">{r.duration_ms.toFixed(2)}</td>
                  <td className="py-2 whitespace-nowrap font-mono text-[10px] text-[#64748B]">{fmtTime(r.executed_at)}</td>
                </tr>
              ))}
              {results.length === 0 && (
                <tr><td colSpan={8} className="py-6 text-center text-[#8B9BB0]">No test executions yet. Click "Execute Test Suite" above to run automated verification.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
