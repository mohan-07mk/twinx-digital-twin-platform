export interface User {
  id: number;
  email: string;
  full_name: string;
  role: 'admin' | 'engineer' | 'viewer';
  is_active: boolean;
  created_at: string;
}

export interface EquipmentConfig {
  sampling_interval_sec: number;
  simulation_speed: number;
  operating_mode: string;
  nominal_values: Record<string, number>;
  sensor_limits: Record<string, Record<string, number>>;
  noise_config: Record<string, number>;
}

export interface Equipment {
  id: number;
  equipment_code: string;
  name: string;
  equipment_type: 'industrial_elevator' | 'industrial_motor' | 'automotive_ecu' | 'automotive_bms';
  category: 'industrial' | 'automotive';
  description: string;
  status: 'online' | 'warning' | 'critical' | 'offline';
  health_score: number;
  operating_hours: number;
  current_parameters: Record<string, any>;
  configuration?: EquipmentConfig;
  created_at: string;
  updated_at: string;
}

export interface SimulationStatus {
  equipment_id: number;
  equipment_code: string;
  equipment_name: string;
  state: 'running' | 'paused' | 'stopped';
  mode: 'normal' | 'warning' | 'fault';
  speed: number;
  active_scenario?: string | null;
  ticks_executed: number;
  health_score: number;
  status: string;
  updated_at: string;
}

export interface TelemetryPoint {
  id?: number;
  equipment_id: number;
  timestamp: string;
  temperature: number | null;
  vibration: number | null;
  voltage: number | null;
  current: number | null;
  rpm: number | null;
  pressure: number | null;
  speed: number | null;
  battery_soc: number | null;
  health_score: number;
  operating_mode: string;
  sensor_status: string;
  is_anomaly: boolean;
}

export interface ECUModule {
  id: number;
  ecu_code: string;
  name: string;
  ecu_type: string;
  equipment_id: number | null;
  status: string;
  comm_status: string;
  diag_status: string;
  firmware_version: string;
  can_tx_id: string;
  last_heartbeat: string;
  active_dtc_count: number;
}

export interface ECUSignal {
  id: number;
  ecu_id: number;
  signal_name: string;
  value: number;
  unit: string;
  min_value: number | null;
  max_value: number | null;
  status: string;
  updated_at: string;
}

export interface DTCRecord {
  id: number;
  dtc_code: string;
  description: string;
  severity: string;
  status: string;
  equipment_id: number | null;
  ecu_id: number | null;
  source: string;
  details: Record<string, any>;
  detected_at: string;
  cleared_at: string | null;
}

export interface CANMessage {
  id?: number;
  arbitration_id: number;
  arbitration_id_hex: string;
  message_name: string;
  source_node: string;
  direction: string;
  dlc: number;
  data_hex: string;
  decoded_signals: Record<string, number>;
  bus_mode: string;
  is_error_frame: boolean;
  timestamp: string;
}

export interface AnomalyEvent {
  id: number;
  equipment_id: number;
  is_anomaly: boolean;
  predicted_fault_category: string;
  anomaly_score: number;
  confidence: number | null;
  severity: string;
  model_used: string;
  explanation: string;
  abnormal_parameters: string[];
  sensor_snapshot: Record<string, any>;
  detected_at: string;
}

export interface MaintenanceRecord {
  id: number;
  equipment_id: number;
  health_score: number;
  status: 'healthy' | 'warning' | 'critical';
  priority: string;
  risk_level: string;
  predicted_window: string;
  recommendation: string;
  contributing_factors: string[];
  resolved: boolean;
  created_at: string;
}

export interface TestCase {
  id: number;
  test_code: string;
  suite_id: number;
  name: string;
  category: string;
  description: string;
  preconditions: string;
  input_conditions: Record<string, any>;
  expected_result: string;
  target_ecu_type: string;
}

export interface TestSuite {
  id: number;
  suite_code: string;
  name: string;
  description: string;
  category: string;
  test_cases: TestCase[];
}

export interface TestExecution {
  id: number;
  run_id: string;
  test_case_id: number;
  test_code?: string;
  test_name?: string;
  category?: string;
  ecu_id: number | null;
  status: 'PASS' | 'FAIL' | 'ERROR';
  expected_value: string;
  actual_value: string;
  error_details: string | null;
  duration_ms: number;
  executed_by: string;
  executed_at: string;
}

export interface FaultInjectionRecord {
  id: number;
  equipment_id: number;
  fault_type: string;
  severity: number;
  active: boolean;
  parameters: Record<string, any>;
  injected_by: string;
  injected_at: string;
  cleared_at: string | null;
}

export interface Scenario {
  id: string;
  name: string;
  description: string;
  equipment_code: string;
  mode: string;
  fault_type: string | null;
  severity: number;
}

export interface SystemAlert {
  id: number;
  equipment_id: number | null;
  alert_type?: string;
  severity: string;
  title: string;
  message: string;
  acknowledged: boolean;
  created_at: string;
}

export interface AuditLog {
  id: number;
  user_email: string;
  action: string;
  entity_type: string;
  entity_id: string | null;
  details: Record<string, any>;
  created_at: string;
}
