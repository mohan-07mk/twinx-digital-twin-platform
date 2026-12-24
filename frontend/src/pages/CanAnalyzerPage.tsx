import React, { useEffect, useState } from 'react';
import { Send } from 'lucide-react';
import { useTelemetry } from '../context/TelemetryContext';
import { api } from '../services/api';
import { fmtTime, PageHeader, StatusBadge } from '../components/ui';

export const CanAnalyzerPage: React.FC = () => {
  const { liveCanFrames } = useTelemetry();
  const [status, setStatus] = useState<any>(null);
  const [idFilter, setIdFilter] = useState('');
  const [errorsOnly, setErrorsOnly] = useState(false);
  const [arbId, setArbId] = useState('0x100');
  const [rpm, setRpm] = useState('2500');
  const [temp, setTemp] = useState('90');
  const [txStatus, setTxStatus] = useState<string | null>(null);

  useEffect(() => {
    api.get('/can/status').then((r) => setStatus(r.data)).catch(() => {});
  }, []);

  const filtered = liveCanFrames.filter((f) => {
    if (errorsOnly && !f.is_error_frame) return false;
    if (idFilter && !f.arbitration_id_hex.toLowerCase().includes(idFilter.toLowerCase()) && !f.message_name.toLowerCase().includes(idFilter.toLowerCase())) {
      return false;
    }
    return true;
  });

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const idNum = parseInt(arbId, 16);
      const res = await api.post('/can/send', {
        arbitration_id: idNum,
        signals: { EngineRPM: Number(rpm), CoolantTemp: Number(temp), ThrottlePos: 35, OilPressure: 4.2, EngineLoad: 48, FaultFlags: 0 },
        source_node: 'TESTER',
      });
      setTxStatus(`Sent ${res.data.arbitration_id_hex} [${res.data.data_hex}]`);
    } catch (err: any) {
      setTxStatus(err?.response?.data?.detail || 'Send failed');
    }
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="CAN Bus Analyzer"
        subtitle="Software-simulated virtual CAN stream with DBC decoding (clearly separated from physical hardware)"
        actions={
          <div className="flex items-center gap-2 text-xs">
            <span className="rounded-lg border border-[#00D1FF]/35 bg-[#00D1FF]/10 px-2.5 py-1 font-mono text-[10px] text-[#00D1FF]">
              BUS: {status?.bus_mode || 'virtual_internal'}
            </span>
            <span className="rounded-lg border border-[#253041] bg-[#151B23] px-2.5 py-1 font-mono text-[10px] text-[#B6FF00]">
              DBC: {status?.dbc_backend || 'pure_python'}
            </span>
          </div>
        }
      />

      {/* Transmit Frame */}
      <form onSubmit={handleSend} className="twinx-card flex flex-wrap items-end gap-3 p-4">
        <div className="w-32">
          <label className="mb-1 block text-[10px] uppercase text-[#8B9BB0]">Arb ID (Hex)</label>
          <input value={arbId} onChange={(e) => setArbId(e.target.value)} className="twinx-input font-mono" />
        </div>
        <div className="w-32">
          <label className="mb-1 block text-[10px] uppercase text-[#8B9BB0]">EngineRPM</label>
          <input value={rpm} onChange={(e) => setRpm(e.target.value)} className="twinx-input font-mono" />
        </div>
        <div className="w-32">
          <label className="mb-1 block text-[10px] uppercase text-[#8B9BB0]">CoolantTemp</label>
          <input value={temp} onChange={(e) => setTemp(e.target.value)} className="twinx-input font-mono" />
        </div>
        <button type="submit" className="twinx-btn-primary">
          <Send className="h-3.5 w-3.5" /> Transmit Virtual Frame
        </button>
        {txStatus && <span className="font-mono text-[11px] text-[#B6FF00]">{txStatus}</span>}
      </form>

      {/* Filter Bar */}
      <div className="flex flex-wrap items-center gap-3">
        <input
          value={idFilter}
          onChange={(e) => setIdFilter(e.target.value)}
          placeholder="Filter by ID (0x100) or name (EngineStatus)..."
          className="twinx-input max-w-xs"
        />
        <label className="flex items-center gap-2 text-xs text-slate-300">
          <input type="checkbox" checked={errorsOnly} onChange={(e) => setErrorsOnly(e.target.checked)} className="accent-[#FF4D4F]" />
          Error Frames Only
        </label>
        <span className="ml-auto font-mono text-[11px] text-[#8B9BB0]">{filtered.length} frame(s) displayed</span>
      </div>

      {/* Stream Table */}
      <div className="twinx-card overflow-hidden">
        <div className="max-h-[480px] overflow-auto">
          <table className="w-full text-left text-xs">
            <thead className="sticky top-0 bg-[#0E1319] border-b border-[#253041] text-[10px] uppercase text-[#8B9BB0]">
              <tr>
                <th className="px-3 py-2.5">Timestamp</th>
                <th className="px-3 py-2.5">ID</th>
                <th className="px-3 py-2.5">Message</th>
                <th className="px-3 py-2.5">Node</th>
                <th className="px-3 py-2.5">DLC</th>
                <th className="px-3 py-2.5">Data Bytes (Hex)</th>
                <th className="px-3 py-2.5">Decoded Signals</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#253041]/50 font-mono text-[11px]">
              {filtered.map((f, i) => (
                <tr key={f.id ?? i} className={f.is_error_frame ? 'bg-[#FF4D4F]/10' : 'hover:bg-[#1C2430]'}>
                  <td className="whitespace-nowrap px-3 py-2 text-[#8B9BB0]">{fmtTime(f.timestamp)}</td>
                  <td className="whitespace-nowrap px-3 py-2 font-bold text-[#00D1FF]">{f.arbitration_id_hex}</td>
                  <td className="whitespace-nowrap px-3 py-2 font-sans text-slate-200">
                    {f.is_error_frame ? <StatusBadge status="ERROR" /> : f.message_name}
                  </td>
                  <td className="whitespace-nowrap px-3 py-2 text-[#B6FF00]">{f.source_node}</td>
                  <td className="px-3 py-2 text-slate-300">{f.dlc}</td>
                  <td className="whitespace-nowrap px-3 py-2 text-amber-300">{f.data_hex}</td>
                  <td className="px-3 py-2 font-sans text-[10px] text-slate-300">
                    {f.is_error_frame
                      ? 'CAN Bus-Off / Error Frame Simulated'
                      : Object.entries(f.decoded_signals || {})
                          .map(([k, v]) => `${k}=${v}`)
                          .join(' • ')}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
