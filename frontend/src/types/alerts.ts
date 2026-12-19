export type AlertLifecycleStatus = "ACTIVE" | "ACKNOWLEDGED" | "RESOLVED";

export interface AlertItem {
  alert_id: string;
  event_id: string;
  event_name: string;
  alert_type: string;
  threshold: number;
  current_utilisation: number;
  current_registration_count: number;
  capacity: number;
  message: string;
  status: AlertLifecycleStatus;
  deduplication_key: string;
  created_at: string;
  updated_at: string;
}

export interface AlertListResponse {
  alerts: AlertItem[];
  monitoring_status: string;
  database_configured: boolean;
}
