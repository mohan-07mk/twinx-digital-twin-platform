import React, { useCallback, useEffect, useState } from 'react';
import { RefreshCw, Send, Trash2 } from 'lucide-react';
import { api } from '../services/api';
import { DTCRecord, ECUModule, ECUSignal } from '../types';
import { fmtTime, PageHeader, StatusBadge } from '../components/ui';

export const VirtualEcuPage: React.FC = () => {
  const [ecus, setEcus] = useState<ECUModule[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [signals, setSignals] = useState<ECUSignal[]>([]);
  const [dtcs, setDtcs] = useState<DTCRecord[]>([]);
  const [udsResult, setUdsResult] = useState<any>(null);
  const [sid, setSid] = useState('0x19');
  const [did, setDid] = useState('0xF190');

  const loadEcus = useCallback(async () => {
    const res = await api.get<ECUModule[]>('/ecu');
    setEcus(res.data);
    if (!selectedId && res.data.length > 0) setSelectedId(res.data[0].id);
  }, [selectedId]);

  const loadDetails = useCallback(async (id: number) => {
    const [sRes, dRes] = await Promise.all([
      api.get<ECUSignal[]>(`/ecu/${id}/signals`),
      api.get<DTCRecord[]>(`/ecu/${id}/dtcs`),
    ]);
    setSignals(sRes.data);
    setDtcs(dRes.data);
  }, []);

  useEffect(() => {
    loadEcus();
    const t = window.setInterval(loadEcus, 4000);
    return () => window.clearInterval(t);
  }, [loadEcus]);

  useEffect(() => {
    if (selectedId) {
      loadDetails(selectedId);
      const t = window.setInterval(() => loadDetails(selectedId), 3000);
      return () => window.clearInterval(t);
    }
  }, [selectedId, loadDetails]);

  const sendUds = async () => {
    if (!selectedId) return;
    const res = await api.post(`/ecu/${selectedId}/uds`, {
      service_id: sid,
      sub_function: sid === '0x10' ? '0x03' : undefined,
      did: sid === '0x22' ? did : undefined,
    });
    setUdsResult(res.data);
    loadDetails(selectedId);
    loadEcus();
  };

  const clearDtcs = async () => {
    if (!selectedId) return;
    const res = await api.post(`/ecu/${selectedId}/clear-dtc`);
    setUdsResult(res.data);
    loadDetails(selectedId);
    loadEcus();
  };

  const activeEcu = ecus.find((e) => e.id === selectedId);

  return (
    <div className="space-y-5">
      <PageHeader
        title="Virtual ECU Lab"
        subtitle="Software-simulated ECU, BMS & BCM modules with live signals, DTC records, and documented UDS-style subset"
        actions={
          <button onClick={() => { loadEcus(); if (selectedId) loadDetails(selectedId); }} className="twinx-btn-secondary">
            <RefreshCw className="h-3.5 w-3.5" /> Refresh
          </button>
        }
      />

      {/* ECU Cards */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        {ecus.map((ecu) => (
          <div
            key={ecu.id}
            onClick={() => setSelectedId(ecu.id)}
            className={`twinx-card cursor-pointer p-4 transition ${
              ecu.id === selectedId ? 'ring-1 ring-[#00D1FF] bg-[#00D1FF]/5' : 'hover:border-[#00D1FF]/40'
            }`}
          >
            <div className="flex items-center justify-between">
              <span className="font-mono text-xs font-bold text-[#00D1FF]">{ecu.ecu_code}</span>
              <StatusBadge status={ecu.status} />
            </div>
            <div className="mt-1 text-sm font-semibold text-white">{ecu.name}</div>
            <div className="mt-3 grid grid-cols-3 gap-2 text-[10px]">
              <div className="rounded bg-[#0B0F14] p-2">
                <div className="text-[#8B9BB0]">COMM</div>
                <div className="mt-0.5"><StatusBadge status={ecu.comm_status} /></div>
              </div>
              <div className="rounded bg-[#0B0F14] p-2">
                <div className="text-[#8B9BB0]">DIAG</div>
                <div className="mt-0.5"><StatusBadge status={ecu.diag_status} /></div>
              </div>
              <div className="rounded bg-[#0B0F14] p-2">
                <div className="text-[#8B9BB0]">TX ID</div>
                <div className="mt-1 font-mono font-semibold text-slate-200">{ecu.can_tx_id}</div>
              </div>
            </div>
            <div className="mt-2.5 flex justify-between text-[10px] text-[#64748B]">
              <span>FW {ecu.firmware_version}</span>
              <span className={ecu.active_dtc_count > 0 ? 'font-semibold text-[#FF6B6B]' : ''}>
                {ecu.active_dtc_count} active DTC(s)
              </span>
            </div>
          </div>
        ))}
      </div>

      {/* Signals & UDS */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-3">
        <div className="twinx-card p-4 xl:col-span-2">
          <h2 className="mb-3 text-sm font-semibold text-white">
            Live ECU Signals — {activeEcu?.ecu_code || ''}
          </h2>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-[#253041] text-[10px] uppercase text-[#8B9BB0]">
                  <th className="py-2 pr-3">Signal Name</th>
                  <th className="py-2 pr-3">Value</th>
                  <th className="py-2 pr-3">Unit</th>
                  <th className="py-2 pr-3">Limits</th>
                  <th className="py-2">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#253041]/50">
                {signals.map((s) => (
                  <tr key={s.id}>
                    <td className="py-2 pr-3 font-mono font-medium text-slate-200">{s.signal_name}</td>
                    <td className="py-2 pr-3 font-mono font-bold text-[#00D1FF]">{s.value === -999 ? 'OPEN' : s.value.toFixed(2)}</td>
                    <td className="py-2 pr-3 text-[#8B9BB0]">{s.unit}</td>
                    <td className="py-2 pr-3 font-mono text-[11px] text-[#64748B]">
                      {s.min_value ?? '—'} .. {s.max_value ?? '—'}
                    </td>
                    <td className="py-2"><StatusBadge status={s.status} /></td>
                  </tr>
                ))}
                {signals.length === 0 && (
                  <tr><td colSpan={5} className="py-4 text-center text-[#8B9BB0]">Waiting for simulation tick...</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        <div className="twinx-card p-4 space-y-3">
          <div>
            <h2 className="text-sm font-semibold text-white">UDS-Style Diagnostic Console</h2>
            <p className="text-[10px] text-[#8B9BB0]">Simulated subset only (not full ISO 14229 compliance)</p>
          </div>
          <select value={sid} onChange={(e) => setSid(e.target.value)} className="twinx-input">
            <option value="0x10">0x10 — DiagnosticSessionControl</option>
            <option value="0x19">0x19 — ReadDTCInformation</option>
            <option value="0x22">0x22 — ReadDataByIdentifier</option>
            <option value="0x3E">0x3E — TesterPresent</option>
            <option value="0x14">0x14 — ClearDiagnosticInformation</option>
          </select>
          {sid === '0x22' && (
            <select value={did} onChange={(e) => setDid(e.target.value)} className="twinx-input">
              <option value="0xF190">0xF190 — Simulated VIN</option>
              <option value="0xF189">0xF189 — Firmware Version</option>
              <option value="0xF100">0xF100 — Live Signals Snapshot</option>
            </select>
          )}
          <div className="flex gap-2">
            <button onClick={sendUds} className="twinx-btn-primary flex-1">
              <Send className="h-3.5 w-3.5" /> Send Service
            </button>
            <button onClick={clearDtcs} className="twinx-btn-danger">
              <Trash2 className="h-3.5 w-3.5" /> Clear DTCs
            </button>
          </div>
          {udsResult && (
            <pre className="max-h-52 overflow-auto rounded-lg border border-[#253041] bg-[#0B0F14] p-2.5 font-mono text-[10px] text-[#B6FF00]">
              {JSON.stringify(udsResult, null, 2)}
            </pre>
          )}
        </div>
      </div>

      {/* DTC History */}
      <div className="twinx-card p-4">
        <h2 className="mb-3 text-sm font-semibold text-white">Diagnostic Trouble Codes (DTC) History</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-[#253041] text-[10px] uppercase text-[#8B9BB0]">
                <th className="py-2 pr-3">Code</th>
                <th className="py-2 pr-3">Description</th>
                <th className="py-2 pr-3">Severity</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2">Detected At</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#253041]/50">
              {dtcs.map((d) => (
                <tr key={d.id}>
                  <td className="py-2 pr-3 font-mono font-bold text-[#00D1FF]">{d.dtc_code}</td>
                  <td className="py-2 pr-3 text-slate-200">{d.description}</td>
                  <td className="py-2 pr-3"><StatusBadge status={d.severity} /></td>
                  <td className="py-2 pr-3"><StatusBadge status={d.status} /></td>
                  <td className="py-2 font-mono text-[11px] text-[#8B9BB0]">{fmtTime(d.detected_at)}</td>
                </tr>
              ))}
              {dtcs.length === 0 && (
                <tr><td colSpan={5} className="py-4 text-center text-[#8B9BB0]">No DTCs recorded for this ECU.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
