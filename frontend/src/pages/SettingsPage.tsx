import React, { useEffect, useState } from 'react';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { AuditLog, SystemAlert } from '../types';
import { fmtTime, PageHeader, StatusBadge } from '../components/ui';

export const SettingsPage: React.FC = () => {
  const { user } = useAuth();
  const [auditLogs, setAuditLogs] = useState<AuditLog[]>([]);
  const [alerts, setAlerts] = useState<SystemAlert[]>([]);
  const [canInfo, setCanInfo] = useState<any>(null);

  const load = async () => {
    const [aRes, alRes, cRes] = await Promise.all([
      api.get<AuditLog[]>('/audit-logs?limit=30'),
      api.get<SystemAlert[]>('/alerts?limit=25'),
      api.get('/can/status'),
    ]);
    setAuditLogs(aRes.data);
    setAlerts(alRes.data);
    setCanInfo(cRes.data);
  };

  useEffect(() => {
    load();
  }, []);

  const ackAlert = async (id: number) => {
    await api.post(`/alerts/${id}/ack`);
    await load();
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="Platform Settings & Audit"
        subtitle="System configuration, alert acknowledgment, security profile, and simulation environment status"
      />

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div className="twinx-card p-5 space-y-2 text-xs">
          <h2 className="text-sm font-semibold text-white mb-2">Authenticated Profile</h2>
          <div className="flex justify-between"><span className="text-[#8B9BB0]">Name</span><span className="text-white">{user?.full_name || 'Guest'}</span></div>
          <div className="flex justify-between"><span className="text-[#8B9BB0]">Email</span><span className="font-mono text-[#00D1FF]">{user?.email || '—'}</span></div>
          <div className="flex justify-between"><span className="text-[#8B9BB0]">RBAC Role</span><StatusBadge status={user?.role || 'viewer'} /></div>
        </div>

        <div className="twinx-card p-5 space-y-2 text-xs">
          <h2 className="text-sm font-semibold text-white mb-2">Simulation Environment</h2>
          <div className="flex justify-between"><span className="text-[#8B9BB0]">CAN Bus Backend</span><span className="font-mono text-[#B6FF00]">{canInfo?.bus_mode || 'virtual_internal'}</span></div>
          <div className="flex justify-between"><span className="text-[#8B9BB0]">DBC Parser</span><span className="font-mono text-[#00D1FF]">{canInfo?.dbc_backend || 'pure_python'}</span></div>
          <div className="flex justify-between"><span className="text-[#8B9BB0]">DBC File</span><span className="font-mono text-slate-200">{canInfo?.dbc_file || 'twinx_vehicle.dbc'}</span></div>
          <div className="flex justify-between"><span className="text-[#8B9BB0]">Physical Hardware Connected</span><span className="font-mono text-[#FFB020]">FALSE (Software Simulation)</span></div>
        </div>
      </div>

      <div className="twinx-card p-4">
        <h2 className="mb-3 text-sm font-semibold text-white">System Alerts</h2>
        <div className="space-y-2 max-h-60 overflow-y-auto">
          {alerts.map((al) => (
            <div key={al.id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[#253041] bg-[#0B0F14] px-3 py-2 text-xs">
              <div>
                <div className="flex items-center gap-2">
                  <StatusBadge status={al.severity} />
                  <span className="font-semibold text-slate-100">{al.title}</span>
                </div>
                <div className="mt-0.5 text-[10px] text-[#8B9BB0]">{fmtTime(al.created_at)}</div>
              </div>
              {al.acknowledged ? (
                <StatusBadge status="resolved" />
              ) : (
                <button onClick={() => ackAlert(al.id)} className="twinx-btn-secondary">Acknowledge</button>
              )}
            </div>
          ))}
          {alerts.length === 0 && <div className="py-4 text-center text-xs text-[#8B9BB0]">No active alerts.</div>}
        </div>
      </div>

      <div className="twinx-card p-4">
        <h2 className="mb-3 text-sm font-semibold text-white">Security & Operations Audit Log</h2>
        <div className="overflow-x-auto max-h-64">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-[#253041] text-[10px] uppercase text-[#8B9BB0]">
                <th className="py-2 pr-3">Time</th>
                <th className="py-2 pr-3">Actor</th>
                <th className="py-2 pr-3">Action</th>
                <th className="py-2 pr-3">Entity</th>
                <th className="py-2">ID</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#253041]/50 font-mono text-[11px]">
              {auditLogs.map((l) => (
                <tr key={l.id}>
                  <td className="py-1.5 pr-3 text-[#8B9BB0]">{fmtTime(l.created_at)}</td>
                  <td className="py-1.5 pr-3 text-[#00D1FF]">{l.user_email}</td>
                  <td className="py-1.5 pr-3 text-slate-200">{l.action}</td>
                  <td className="py-1.5 pr-3 text-[#8B9BB0]">{l.entity_type}</td>
                  <td className="py-1.5 text-slate-300">{l.entity_id || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
