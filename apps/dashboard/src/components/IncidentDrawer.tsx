"use client";

import { useEffect, useState } from "react";
import {
  Badge,
  Button,
  Descriptions,
  Divider,
  Drawer,
  Input,
  Space,
  Spin,
  Tag,
  Timeline,
  Typography,
  message,
} from "antd";
import { EnvironmentOutlined } from "@ant-design/icons";
import {
  CLASS_META,
  Incident,
  IncidentEvent,
  STATUS_META,
} from "@/types/incident";

interface Props {
  incident: Incident | null;
  apiBase: string;
  onClose: () => void;
  onUpdated: () => void;
}

const NEXT_ACTIONS: Record<
  string,
  Array<{ to: string; label: string; danger?: boolean; primary?: boolean }>
> = {
  reported: [
    { to: "verified", label: "Verify Incident", primary: true },
    { to: "rejected", label: "Reject", danger: true },
  ],
  verified: [
    { to: "assigned", label: "Assign Team", primary: true },
    { to: "rejected", label: "Reject", danger: true },
  ],
  assigned: [{ to: "in_progress", label: "Start Repair", primary: true }],
  in_progress: [
    { to: "repaired_pending_verification", label: "Mark Repaired", primary: true },
  ],
  repaired_pending_verification: [
    { to: "resolved", label: "Resolve & Close", primary: true },
    { to: "reopened", label: "Reopen" },
  ],
  resolved: [{ to: "reopened", label: "Reopen" }],
  reopened: [{ to: "assigned", label: "Reassign", primary: true }],
};

export default function IncidentDrawer({
  incident,
  apiBase,
  onClose,
  onUpdated,
}: Props) {
  const [events, setEvents] = useState<IncidentEvent[]>([]);
  const [loadingEvents, setLoadingEvents] = useState(false);
  const [reason, setReason] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!incident) return;
    setReason("");
    setLoadingEvents(true);
    fetch(`${apiBase}/incidents/${incident.id}/events`)
      .then((r) => (r.ok ? r.json() : []))
      .then((data) => setEvents(Array.isArray(data) ? data : []))
      .catch(() => setEvents([]))
      .finally(() => setLoadingEvents(false));
  }, [incident, apiBase]);

  async function handleTransition(toStatus: string, defaultLabel: string) {
    if (!incident) return;
    setSubmitting(true);
    try {
      const res = await fetch(`${apiBase}/incidents/${incident.id}/transitions`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          toStatus,
          reason: reason.trim() || `${defaultLabel} via Operations Console`,
        }),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        message.error(err?.error?.message || "Status transition failed");
        return;
      }
      message.success(`Updated to ${STATUS_META[toStatus]?.label || toStatus}`);
      onUpdated();
      onClose();
    } catch {
      message.error("Unable to reach Core API");
    } finally {
      setSubmitting(false);
    }
  }

  const clsMeta = incident ? CLASS_META[incident.class_name] : undefined;
  const stMeta = incident ? STATUS_META[incident.status] : undefined;
  const actions = incident ? NEXT_ACTIONS[incident.status] || [] : [];

  return (
    <Drawer
      title={incident ? `${incident.incident_code} — Incident Details` : ""}
      open={Boolean(incident)}
      onClose={onClose}
      width={500}
      destroyOnClose
    >
      {incident && (
        <>
          <Descriptions column={1} bordered size="small">
            <Descriptions.Item label="Title">{incident.title}</Descriptions.Item>
            <Descriptions.Item label="Damage Class">
              <Tag color={clsMeta?.color || "blue"}>
                {clsMeta?.label || incident.class_name}
              </Tag>
            </Descriptions.Item>
            <Descriptions.Item label="Status">
              <Badge
                status={stMeta?.badge || "default"}
                text={stMeta?.label || incident.status}
              />
            </Descriptions.Item>
            <Descriptions.Item label="Coordinates (WGS 84)">
              <Space>
                <span>
                  {incident.latitude.toFixed(6)}, {incident.longitude.toFixed(6)}
                </span>
                <Button
                  type="link"
                  size="small"
                  icon={<EnvironmentOutlined />}
                  href={`https://www.openstreetmap.org/?mlat=${incident.latitude}&mlon=${incident.longitude}#map=18/${incident.latitude}/${incident.longitude}`}
                  target="_blank"
                >
                  OpenStreetMap
                </Button>
              </Space>
            </Descriptions.Item>
            <Descriptions.Item label="GPS Accuracy">
              {incident.location_accuracy_m != null
                ? `±${incident.location_accuracy_m} m`
                : "Not reported"}
            </Descriptions.Item>
            <Descriptions.Item label="Reported">
              {new Date(incident.created_at).toLocaleString()}
            </Descriptions.Item>
            {incident.description && (
              <Descriptions.Item label="Notes">
                {incident.description}
              </Descriptions.Item>
            )}
          </Descriptions>

          {actions.length > 0 && (
            <>
              <Divider orientation="left" plain>
                Workflow Action
              </Divider>
              <Space direction="vertical" style={{ width: "100%" }} size="middle">
                <Input.TextArea
                  rows={2}
                  placeholder="Optional reviewer/operations note (recorded in audit log)"
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                />
                <Space wrap>
                  {actions.map((act) => (
                    <Button
                      key={act.to}
                      type={act.primary ? "primary" : "default"}
                      danger={act.danger}
                      loading={submitting}
                      onClick={() => handleTransition(act.to, act.label)}
                    >
                      {act.label}
                    </Button>
                  ))}
                </Space>
              </Space>
            </>
          )}

          <Divider orientation="left" plain>
            Audit History
          </Divider>
          {loadingEvents ? (
            <Spin />
          ) : events.length === 0 ? (
            <Typography.Text type="secondary">No audit events recorded.</Typography.Text>
          ) : (
            <Timeline
              items={events.map((ev) => ({
                children: (
                  <div>
                    <Typography.Text strong>{ev.event_type}</Typography.Text>
                    {ev.reason && <div>{ev.reason}</div>}
                    <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                      {new Date(ev.created_at).toLocaleString()}
                    </Typography.Text>
                  </div>
                ),
              }))}
            />
          )}
        </>
      )}
    </Drawer>
  );
}
