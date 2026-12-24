import React from 'react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts';

export const StatusBadge: React.FC<{ status: string }> = ({ status }) => {
  const s = (status || '').toLowerCase();
  let cls = 'bg-slate-700/40 text-slate-300 border-slate-600/40';
  if (['online', 'active', 'healthy', 'pass', 'normal', 'valid', 'cleared', 'low', 'resolved'].includes(s)) {
    cls = 'bg-[#B6FF00]/10 text-[#B6FF00] border-[#B6FF00]/30';
  } else if (['warning', 'degraded', 'paused', 'medium', 'moderate', 'pending', 'high', 'intermittent'].includes(s)) {
    cls = 'bg-[#FFB020]/15 text-[#FFB020] border-[#FFB020]/30';
  } else if (['critical', 'fault', 'fail', 'error', 'bus_off', 'timeout', 'disconnected', 'urgent', 'severe', 'offline'].includes(s)) {
    cls = 'bg-[#FF4D4F]/15 text-[#FF6B6B] border-[#FF4D4F]/35';
  } else if (['running', 'info'].includes(s)) {
    cls = 'bg-[#00D1FF]/15 text-[#00D1FF] border-[#00D1FF]/35';
  }
  return (
    <span className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide ${cls}`}>
      {status}
    </span>
  );
};

export const KpiCard: React.FC<{
  label: string;
  value: string | number;
  sub?: string;
  accent?: 'cyan' | 'lime' | 'amber' | 'red';
  icon?: React.ReactNode;
}> = ({ label, value, sub, accent = 'cyan', icon }) => {
  const colorMap = {
    cyan: 'text-[#00D1FF]',
    lime: 'text-[#B6FF00]',
    amber: 'text-[#FFB020]',
    red: 'text-[#FF6B6B]',
  };
  return (
    <div className="twinx-card flex flex-col justify-between p-4">
      <div className="flex items-center justify-between">
        <span className="text-[11px] font-medium uppercase tracking-wider text-[#8B9BB0]">{label}</span>
        {icon && <span className={`${colorMap[accent]} opacity-80`}>{icon}</span>}
      </div>
      <div className={`mt-2 font-mono text-2xl font-bold ${colorMap[accent]}`}>{value}</div>
      {sub && <div className="mt-1 text-[11px] text-[#8B9BB0]">{sub}</div>}
    </div>
  );
};

export const PageHeader: React.FC<{
  title: string;
  subtitle: string;
  actions?: React.ReactNode;
}> = ({ title, subtitle, actions }) => (
  <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
    <div>
      <h1 className="text-xl font-bold tracking-tight text-white">{title}</h1>
      <p className="mt-0.5 text-xs text-[#8B9BB0]">{subtitle}</p>
    </div>
    {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
  </div>
);

export const HealthBar: React.FC<{ score: number }> = ({ score }) => {
  const color = score >= 80 ? '#B6FF00' : score >= 55 ? '#FFB020' : '#FF4D4F';
  return (
    <div className="flex items-center gap-2">
      <div className="h-2 flex-1 overflow-hidden rounded-full bg-[#0B0F14]">
        <div
          className="h-full rounded-full transition-all duration-500"
          style={{ width: `${Math.max(0, Math.min(100, score))}%`, backgroundColor: color }}
        />
      </div>
      <span className="w-11 text-right font-mono text-xs font-semibold" style={{ color }}>
        {score.toFixed(1)}%
      </span>
    </div>
  );
};

export const LiveLineChart: React.FC<{
  title: string;
  unit: string;
  data: any[];
  dataKey: string;
  color: string;
  height?: number;
}> = ({ title, unit, data, dataKey, color, height = 190 }) => {
  const chartData = data.map((d) => ({
    ...d,
    timeLabel: d.timestamp ? new Date(d.timestamp.endsWith('Z') ? d.timestamp : `${d.timestamp}Z`).toLocaleTimeString([], { hour12: false, minute: '2-digit', second: '2-digit' }) : '',
  }));
  const latest = data.length > 0 ? data[data.length - 1][dataKey] : null;
  const gradId = `grad_${dataKey}_${color.replace('#', '')}`;

  return (
    <div className="twinx-card p-4">
      <div className="mb-2 flex items-center justify-between">
        <span className="text-xs font-semibold text-slate-200">{title}</span>
        <span className="font-mono text-xs font-bold" style={{ color }}>
          {latest !== null && latest !== undefined ? `${Number(latest).toFixed(1)} ${unit}` : 'DISCONNECTED'}
        </span>
      </div>
      <div style={{ height }}>
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={chartData} margin={{ top: 4, right: 6, left: -18, bottom: 0 }}>
            <defs>
              <linearGradient id={gradId} x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor={color} stopOpacity={0.28} />
                <stop offset="95%" stopColor={color} stopOpacity={0.01} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" vertical={false} />
            <XAxis dataKey="timeLabel" tick={{ fill: '#64748B', fontSize: 10 }} axisLine={false} tickLine={false} minTickGap={24} />
            <YAxis tick={{ fill: '#64748B', fontSize: 10 }} axisLine={false} tickLine={false} />
            <Tooltip
              contentStyle={{ backgroundColor: '#0B0F14', border: '1px solid #253041', borderRadius: 8, fontSize: 11 }}
              labelStyle={{ color: '#8B9BB0' }}
            />
            <Area
              type="monotone"
              dataKey={dataKey}
              stroke={color}
              strokeWidth={2}
              fill={`url(#${gradId})`}
              isAnimationActive={false}
              connectNulls={false}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
};

export const fmtTime = (iso?: string | null) => {
  if (!iso) return '—';
  const normalized = iso.endsWith('Z') || iso.includes('+') ? iso : `${iso}Z`;
  const d = new Date(normalized);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString([], { month: 'short', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false });
};
