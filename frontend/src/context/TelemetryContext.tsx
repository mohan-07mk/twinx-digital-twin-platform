import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react';
import { api, getWsUrl } from '../services/api';
import { CANMessage, Equipment, SimulationStatus, TelemetryPoint } from '../types';

interface TelemetryContextValue {
  equipment: Equipment[];
  simulations: SimulationStatus[];
  liveHistory: Record<number, TelemetryPoint[]>;
  liveCanFrames: CANMessage[];
  wsConnected: boolean;
  lastTickAt: string | null;
  refreshEquipment: () => Promise<void>;
}

const TelemetryContext = createContext<TelemetryContextValue | undefined>(undefined);

export const TelemetryProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [equipment, setEquipment] = useState<Equipment[]>([]);
  const [simulations, setSimulations] = useState<SimulationStatus[]>([]);
  const [liveHistory, setLiveHistory] = useState<Record<number, TelemetryPoint[]>>({});
  const [liveCanFrames, setLiveCanFrames] = useState<CANMessage[]>([]);
  const [wsConnected, setWsConnected] = useState(false);
  const [lastTickAt, setLastTickAt] = useState<string | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimer = useRef<number | null>(null);

  const refreshEquipment = useCallback(async () => {
    try {
      const [eqRes, simRes] = await Promise.all([
        api.get<Equipment[]>('/equipment'),
        api.get<SimulationStatus[]>('/simulation/status'),
      ]);
      setEquipment(eqRes.data);
      setSimulations(simRes.data);
    } catch {
      // backend may still be starting
    }
  }, []);

  useEffect(() => {
    refreshEquipment();
    // Pre-populate historical telemetry for every seeded equipment unit
    api
      .get<Equipment[]>('/equipment')
      .then(async (res) => {
        const map: Record<number, TelemetryPoint[]> = {};
        await Promise.all(
          res.data.map(async (eq) => {
            try {
              const tRes = await api.get<TelemetryPoint[]>(`/telemetry/${eq.id}?limit=40`);
              map[eq.id] = tRes.data;
            } catch {
              map[eq.id] = [];
            }
          })
        );
        setLiveHistory(map);
      })
      .catch(() => {});

    api
      .get<CANMessage[]>('/can/messages?limit=40')
      .then((res) => setLiveCanFrames(res.data))
      .catch(() => {});
  }, [refreshEquipment]);

  useEffect(() => {
    let active = true;

    const connect = () => {
      if (!active) return;
      try {
        const token = localStorage.getItem('twinx_token');
        const wsBase = getWsUrl();
        const wsUrl = token ? `${wsBase}${wsBase.includes('?') ? '&' : '?'}token=${encodeURIComponent(token)}` : wsBase;
        const ws = new WebSocket(wsUrl);
        wsRef.current = ws;

        ws.onopen = () => {
          if (!active) return;
          setWsConnected(true);
        };

        ws.onmessage = (event) => {
          try {
            const msg = JSON.parse(event.data);
            if (msg.type === 'telemetry_batch' && Array.isArray(msg.updates)) {
              setLastTickAt(msg.timestamp);

              setEquipment((prev) =>
                prev.map((eq) => {
                  const u = msg.updates.find((x: any) => x.equipment_id === eq.id);
                  if (!u) return eq;
                  return {
                    ...eq,
                    status: u.status,
                    health_score: u.health_score,
                    current_parameters: {
                      ...u.telemetry,
                      active_faults: u.active_faults,
                      last_prediction: u.ai_prediction?.category,
                      anomaly_score: u.ai_prediction?.score,
                    },
                  };
                })
              );

              setSimulations((prev) =>
                prev.map((s) => {
                  const u = msg.updates.find((x: any) => x.equipment_id === s.equipment_id);
                  if (!u) return s;
                  return {
                    ...s,
                    state: u.sim_state,
                    mode: u.mode,
                    ticks_executed: u.ticks,
                    health_score: u.health_score,
                    status: u.status,
                  };
                })
              );

              setLiveHistory((prev) => {
                const next = { ...prev };
                for (const u of msg.updates) {
                  const pt: TelemetryPoint = {
                    equipment_id: u.equipment_id,
                    timestamp: u.timestamp,
                    temperature: u.telemetry.temperature,
                    vibration: u.telemetry.vibration,
                    voltage: u.telemetry.voltage,
                    current: u.telemetry.current,
                    rpm: u.telemetry.rpm,
                    pressure: u.telemetry.pressure,
                    speed: u.telemetry.speed,
                    battery_soc: u.telemetry.battery_soc,
                    health_score: u.health_score,
                    operating_mode: u.mode,
                    sensor_status: u.telemetry.sensor_status,
                    is_anomaly: u.is_anomaly,
                  };
                  const arr = next[u.equipment_id] ? [...next[u.equipment_id], pt] : [pt];
                  next[u.equipment_id] = arr.slice(-50);
                }
                return next;
              });

              const incomingFrames: CANMessage[] = [];
              for (const u of msg.updates) {
                if (Array.isArray(u.can_frames)) {
                  incomingFrames.push(...u.can_frames);
                }
              }
              if (incomingFrames.length > 0) {
                setLiveCanFrames((prev) => [...incomingFrames, ...prev].slice(0, 80));
              }
            }
          } catch {
            // ignore malformed frame
          }
        };

        ws.onclose = () => {
          if (!active) return;
          setWsConnected(false);
          reconnectTimer.current = window.setTimeout(connect, 2500);
        };

        ws.onerror = () => {
          ws.close();
        };
      } catch {
        setWsConnected(false);
        reconnectTimer.current = window.setTimeout(connect, 3000);
      }
    };

    connect();
    const poll = window.setInterval(refreshEquipment, 8000);

    return () => {
      active = false;
      window.clearInterval(poll);
      if (reconnectTimer.current) window.clearTimeout(reconnectTimer.current);
      if (wsRef.current) wsRef.current.close();
    };
  }, [refreshEquipment]);

  return (
    <TelemetryContext.Provider
      value={{
        equipment,
        simulations,
        liveHistory,
        liveCanFrames,
        wsConnected,
        lastTickAt,
        refreshEquipment,
      }}
    >
      {children}
    </TelemetryContext.Provider>
  );
};

export const useTelemetry = () => {
  const ctx = useContext(TelemetryContext);
  if (!ctx) throw new Error('useTelemetry must be used inside TelemetryProvider');
  return ctx;
};
