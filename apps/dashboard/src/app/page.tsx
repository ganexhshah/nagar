"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Alert,
  Badge,
  Button,
  Card,
  Col,
  Input,
  Layout,
  Row,
  Select,
  Space,
  Statistic,
  Table,
  Tag,
  Typography,
} from "antd";
import type { ColumnsType } from "antd/es/table";
import {
  CameraOutlined,
  EnvironmentOutlined,
  ReloadOutlined,
  SearchOutlined,
} from "@ant-design/icons";
import IncidentDrawer from "@/components/IncidentDrawer";
import ScanPhotoModal from "@/components/ScanPhotoModal";
import { CLASS_META, Incident, STATUS_META } from "@/types/incident";

const { Header, Content } = Layout;

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8080/api/v1";
const AI_WORKER_BASE =
  process.env.NEXT_PUBLIC_AI_WORKER_URL || "http://localhost:8000";

export default function DashboardPage() {
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [loading, setLoading] = useState(true);
  const [apiError, setApiError] = useState<string | null>(null);

  const [statusFilter, setStatusFilter] = useState<string | undefined>();
  const [classFilter, setClassFilter] = useState<string | undefined>();
  const [search, setSearch] = useState("");

  const [selectedIncident, setSelectedIncident] = useState<Incident | null>(null);
  const [scanOpen, setScanOpen] = useState(false);

  const loadIncidents = useCallback(async () => {
    setLoading(true);
    setApiError(null);
    const params = new URLSearchParams({ size: "100" });
    if (statusFilter) params.set("status", statusFilter);
    if (classFilter) params.set("class", classFilter);

    try {
      const res = await fetch(`${API_BASE}/incidents?${params.toString()}`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      setIncidents(data.items || []);
    } catch {
      setApiError(`Cannot connect to Core API (${API_BASE}).`);
      setIncidents([]);
    } finally {
      setLoading(false);
    }
  }, [statusFilter, classFilter]);

  useEffect(() => {
    loadIncidents();
  }, [loadIncidents]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return incidents;
    return incidents.filter(
      (i) =>
        i.incident_code.toLowerCase().includes(q) ||
        i.title.toLowerCase().includes(q) ||
        i.class_name.toLowerCase().includes(q)
    );
  }, [incidents, search]);

  const stats = useMemo(() => {
    let pending = 0;
    let active = 0;
    let resolved = 0;
    for (const i of incidents) {
      if (i.status === "reported") pending++;
      else if (i.status === "resolved") resolved++;
      else if (["verified", "assigned", "in_progress", "repaired_pending_verification"].includes(i.status)) active++;
    }
    return { total: incidents.length, pending, active, resolved };
  }, [incidents]);

  const columns: ColumnsType<Incident> = [
    {
      title: "Code",
      dataIndex: "incident_code",
      key: "incident_code",
      width: 130,
      render: (code: string) => <Typography.Text strong>{code}</Typography.Text>,
    },
    {
      title: "Damage Type",
      dataIndex: "class_name",
      key: "class_name",
      width: 160,
      render: (cls: string) => (
        <Tag color={CLASS_META[cls]?.color || "blue"}>
          {CLASS_META[cls]?.label || cls}
        </Tag>
      ),
    },
    {
      title: "Title",
      dataIndex: "title",
      key: "title",
      ellipsis: true,
    },
    {
      title: "Status",
      dataIndex: "status",
      key: "status",
      width: 140,
      render: (st: string) => (
        <Badge
          status={STATUS_META[st]?.badge || "default"}
          text={STATUS_META[st]?.label || st}
        />
      ),
    },
    {
      title: "Location",
      key: "location",
      width: 210,
      render: (_, row) => (
        <Space size={4}>
          <Typography.Text style={{ fontSize: 12 }}>
            {row.latitude.toFixed(4)}, {row.longitude.toFixed(4)}
            {row.location_accuracy_m != null ? ` (±${row.location_accuracy_m}m)` : ""}
          </Typography.Text>
          <Button
            type="link"
            size="small"
            icon={<EnvironmentOutlined />}
            href={`https://www.openstreetmap.org/?mlat=${row.latitude}&mlon=${row.longitude}#map=18/${row.latitude}/${row.longitude}`}
            target="_blank"
            onClick={(e) => e.stopPropagation()}
          />
        </Space>
      ),
    },
    {
      title: "Reported",
      dataIndex: "created_at",
      key: "created_at",
      width: 170,
      render: (ts: string) => (
        <Typography.Text type="secondary" style={{ fontSize: 12 }}>
          {new Date(ts).toLocaleString()}
        </Typography.Text>
      ),
    },
    {
      title: "Action",
      key: "action",
      width: 100,
      render: (_, row) => (
        <Button type="link" size="small" onClick={() => setSelectedIncident(row)}>
          Review
        </Button>
      ),
    },
  ];

  return (
    <Layout style={{ minHeight: "100vh" }}>
      <Header
        style={{
          background: "#ffffff",
          borderBottom: "1px solid #e5e7eb",
          padding: "0 24px",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
        }}
      >
        <Space size={10}>
          <Typography.Title level={4} style={{ margin: 0 }}>
            NAGAR-X
          </Typography.Title>
          <Tag color="blue">Operations Console</Tag>
        </Space>

        <Space>
          <Button icon={<ReloadOutlined />} onClick={loadIncidents}>
            Refresh
          </Button>
          <Button
            type="primary"
            icon={<CameraOutlined />}
            onClick={() => setScanOpen(true)}
          >
            Scan Road Photo
          </Button>
        </Space>
      </Header>

      <Content style={{ padding: 24, maxWidth: 1360, width: "100%", margin: "0 auto" }}>
        {apiError && (
          <Alert
            type="error"
            showIcon
            message={apiError}
            style={{ marginBottom: 16 }}
          />
        )}

        <Row gutter={16} style={{ marginBottom: 16 }}>
          <Col xs={12} sm={6}>
            <Card size="small">
              <Statistic title="Total Incidents" value={stats.total} />
            </Card>
          </Col>
          <Col xs={12} sm={6}>
            <Card size="small">
              <Statistic
                title="Pending Review"
                value={stats.pending}
                valueStyle={{ color: "#d97706" }}
              />
            </Card>
          </Col>
          <Col xs={12} sm={6}>
            <Card size="small">
              <Statistic
                title="Active Repairs"
                value={stats.active}
                valueStyle={{ color: "#1677ff" }}
              />
            </Card>
          </Col>
          <Col xs={12} sm={6}>
            <Card size="small">
              <Statistic
                title="Resolved"
                value={stats.resolved}
                valueStyle={{ color: "#16a34a" }}
              />
            </Card>
          </Col>
        </Row>

        <Card>
          <Space wrap style={{ marginBottom: 16 }}>
            <Input
              allowClear
              prefix={<SearchOutlined />}
              placeholder="Search code or title"
              style={{ width: 240 }}
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
            <Select
              allowClear
              placeholder="Filter by status"
              style={{ width: 180 }}
              value={statusFilter}
              onChange={setStatusFilter}
              options={Object.entries(STATUS_META).map(([value, m]) => ({
                value,
                label: m.label,
              }))}
            />
            <Select
              allowClear
              placeholder="Filter by damage type"
              style={{ width: 190 }}
              value={classFilter}
              onChange={setClassFilter}
              options={Object.entries(CLASS_META).map(([value, m]) => ({
                value,
                label: m.label,
              }))}
            />
          </Space>

          <Table<Incident>
            rowKey="id"
            columns={columns}
            dataSource={filtered}
            loading={loading}
            size="middle"
            pagination={{ pageSize: 12, showSizeChanger: false }}
            onRow={(record) => ({
              onClick: () => setSelectedIncident(record),
              style: { cursor: "pointer" },
            })}
          />
        </Card>
      </Content>

      <IncidentDrawer
        incident={selectedIncident}
        apiBase={API_BASE}
        onClose={() => setSelectedIncident(null)}
        onUpdated={loadIncidents}
      />

      <ScanPhotoModal
        open={scanOpen}
        apiBase={API_BASE}
        aiWorkerBase={AI_WORKER_BASE}
        onClose={() => setScanOpen(false)}
        onIncidentCreated={loadIncidents}
      />
    </Layout>
  );
}
