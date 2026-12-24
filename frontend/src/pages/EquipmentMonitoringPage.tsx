import React, { useState } from 'react';
import { useTelemetry } from '../context/TelemetryContext';
import { HealthBar, LiveLineChart, PageHeader, StatusBadge } from '../components/ui';

export const EquipmentMonitoringPage: React.FC = () => {
  const { equipment, liveHistory } = useTelemetry();
  const [filter, setFilter] = useState<'all' | 'industrial' | 'automotive'>('all');

  const filtered = filter === 'all' ? equipment : equipment.filter((e) => e.category === filter);

  return (
    <div className="space-y-5">
      <PageHeader
        title="Equipment Monitoring"
        subtitle="Unified telemetry comparison across industrial equipment and automotive systems"
        actions={
          <div className="flex gap-1.5 rounded-lg border border-[#253041] bg-[#151B23] p-1">
            {(['all', 'industrial', 'automotive'] as const).map((f) => (
              <button
                key={f}
                onClick={() => setFilter(f)}
                className={`rounded-md px-3 py-1 text-xs font-medium capitalize transition ${
                  filter === f ? 'bg-[#00D1FF] text-[#0B0F14]' : 'text-[#8B9BB0] hover:text-white'
                }`}
              >
                {f}
              </button>
            ))}
          </div>
        }
      />

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {filtered.map((eq) => {
          const hist = liveHistory[eq.id] || [];
          const p = eq.current_parameters || {};
          return (
            <div key={eq.id} className="twinx-card p-5 space-y-4">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-bold text-[#00D1FF]">{eq.equipment_code}</span>
                    <StatusBadge status={eq.category} />
                    <StatusBadge status={eq.status} />
                  </div>
                  <h3 className="mt-1 text-base font-bold text-white">{eq.name}</h3>
                </div>
                <div className="w-32">
                  <HealthBar score={eq.health_score} />
                </div>
              </div>

              <div className="grid grid-cols-4 gap-2 text-center">
                {[
                  ['Temp', p.temperature != null ? `${Number(p.temperature).toFixed(1)}°C` : 'DISC'],
                  ['Vib', p.vibration != null ? `${Number(p.vibration).toFixed(2)}` : '—'],
                  ['Volt', p.voltage != null ? `${Number(p.voltage).toFixed(1)}V` : '—'],
                  ['Curr', p.current != null ? `${Number(p.current).toFixed(1)}A` : '—'],
                ].map(([lbl, val]) => (
                  <div key={lbl} className="rounded-lg bg-[#0B0F14] p-2">
                    <div className="text-[10px] text-[#8B9BB0]">{lbl}</div>
                    <div className="font-mono text-xs font-bold text-slate-100">{val}</div>
                  </div>
                ))}
              </div>

              <LiveLineChart
                title="Temperature Profile"
                unit="°C"
                data={hist}
                dataKey="temperature"
                color={eq.category === 'automotive' ? '#00D1FF' : '#B6FF00'}
                height={145}
              />
            </div>
          );
        })}
      </div>
    </div>
  );
};
