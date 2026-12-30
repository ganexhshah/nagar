export interface Incident {
  id: string;
  incident_code: string;
  class_name: string;
  title: string;
  description?: string;
  latitude: number;
  longitude: number;
  location_accuracy_m?: number | null;
  severity?: string | null;
  status: string;
  created_at: string;
  updated_at?: string;
  resolved_at?: string | null;
}

export interface IncidentEvent {
  id: string;
  incident_id: string;
  event_type: string;
  old_value?: string | Record<string, unknown> | null;
  new_value?: string | Record<string, unknown> | null;
  reason?: string | null;
  created_at: string;
}

export interface AiDetection {
  class_name: string;
  display_name: string;
  confidence: number;
  bbox_xyxy: number[];
}

export const CLASS_META: Record<string, { label: string; color: string }> = {
  pothole: { label: "Pothole", color: "red" },
  longitudinal_crack: { label: "Longitudinal Crack", color: "volcano" },
  transverse_crack: { label: "Transverse Crack", color: "gold" },
  alligator_cracking: { label: "Alligator Cracking", color: "purple" },
};

export const STATUS_META: Record<
  string,
  { label: string; badge: "default" | "processing" | "success" | "warning" | "error" }
> = {
  reported: { label: "Reported", badge: "warning" },
  verified: { label: "Verified", badge: "processing" },
  assigned: { label: "Assigned", badge: "processing" },
  in_progress: { label: "In Progress", badge: "processing" },
  repaired_pending_verification: { label: "Pending Verify", badge: "warning" },
  resolved: { label: "Resolved", badge: "success" },
  rejected: { label: "Rejected", badge: "error" },
  reopened: { label: "Reopened", badge: "warning" },
};
