"use client";

import { useState } from "react";
import {
  Alert,
  Button,
  Col,
  InputNumber,
  List,
  Modal,
  Row,
  Space,
  Tag,
  Typography,
  Upload,
  message,
} from "antd";
import { InboxOutlined, PlusOutlined } from "@ant-design/icons";
import { AiDetection, CLASS_META } from "@/types/incident";

interface Props {
  open: boolean;
  apiBase: string;
  aiWorkerBase: string;
  onClose: () => void;
  onIncidentCreated: () => void;
}

export default function ScanPhotoModal({
  open,
  apiBase,
  aiWorkerBase,
  onClose,
  onIncidentCreated,
}: Props) {
  const [file, setFile] = useState<File | null>(null);
  const [lat, setLat] = useState<number | null>(27.7172);
  const [lon, setLon] = useState<number | null>(85.324);
  const [acc, setAcc] = useState<number | null>(8.0);
  const [scanning, setScanning] = useState(false);
  const [detections, setDetections] = useState<AiDetection[]>([]);
  const [scannedOnce, setScannedOnce] = useState(false);
  const [modelVersion, setModelVersion] = useState<string>("");
  const [creatingIdx, setCreatingIdx] = useState<number | null>(null);

  async function runScan() {
    if (!file) {
      message.warning("Select a road photo first.");
      return;
    }
    setScanning(true);
    setDetections([]);
    try {
      const form = new FormData();
      form.append("file", file);
      if (lat != null && lon != null) {
        form.append("latitude", String(lat));
        form.append("longitude", String(lon));
      }
      if (acc != null) {
        form.append("accuracy_meters", String(acc));
      }

      const res = await fetch(`${aiWorkerBase}/infer/image`, {
        method: "POST",
        body: form,
      });
      if (!res.ok) throw new Error(`AI Worker HTTP ${res.status}`);
      const data = await res.json();
      const report = data.report || {};
      const dets: AiDetection[] = report.frames?.[0]?.detections || [];
      setDetections(dets);
      setModelVersion(report.model_version || "");
      setScannedOnce(true);
    } catch {
      message.error(`Could not reach AI Worker at ${aiWorkerBase}`);
    } finally {
      setScanning(false);
    }
  }

  async function createIncidentFromDetection(det: AiDetection, idx: number) {
    if (lat == null || lon == null) {
      message.warning("Provide latitude and longitude to log an incident.");
      return;
    }
    setCreatingIdx(idx);
    try {
      const res = await fetch(`${apiBase}/incidents`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          className: det.class_name,
          title: `${det.display_name} (${Math.round(det.confidence * 100)}%)`,
          description: `Detected via AI Worker (${modelVersion}) from uploaded road photo.`,
          latitude: lat,
          longitude: lon,
          locationAccuracyM: acc,
        }),
      });
      if (!res.ok) throw new Error("Create failed");
      message.success("Candidate incident logged to PostGIS");
      onIncidentCreated();
    } catch {
      message.error("Failed to create incident in Core API");
    } finally {
      setCreatingIdx(null);
    }
  }

  return (
    <Modal
      title="Scan Road Photo with AI Worker"
      open={open}
      onCancel={onClose}
      footer={null}
      width={560}
      destroyOnClose
    >
      <Space direction="vertical" style={{ width: "100%" }} size="middle">
        <Upload.Dragger
          accept="image/*"
          maxCount={1}
          beforeUpload={(f) => {
            setFile(f);
            setScannedOnce(false);
            setDetections([]);
            return false;
          }}
          onRemove={() => {
            setFile(null);
            setDetections([]);
            setScannedOnce(false);
          }}
        >
          <p className="ant-upload-drag-icon">
            <InboxOutlined />
          </p>
          <p className="ant-upload-text">Click or drag a road image to scan</p>
          <p className="ant-upload-hint">
            Runs on local CPU AI Worker ({aiWorkerBase})
          </p>
        </Upload.Dragger>

        <Row gutter={12}>
          <Col span={8}>
            <Typography.Text type="secondary" style={{ fontSize: 12 }}>
              Latitude (WGS 84)
            </Typography.Text>
            <InputNumber
              style={{ width: "100%" }}
              value={lat}
              onChange={setLat}
              min={-90}
              max={90}
              step={0.0001}
            />
          </Col>
          <Col span={8}>
            <Typography.Text type="secondary" style={{ fontSize: 12 }}>
              Longitude (WGS 84)
            </Typography.Text>
            <InputNumber
              style={{ width: "100%" }}
              value={lon}
              onChange={setLon}
              min={-180}
              max={180}
              step={0.0001}
            />
          </Col>
          <Col span={8}>
            <Typography.Text type="secondary" style={{ fontSize: 12 }}>
              GPS Accuracy (±m)
            </Typography.Text>
            <InputNumber
              style={{ width: "100%" }}
              value={acc}
              onChange={setAcc}
              min={0}
            />
          </Col>
        </Row>

        <Button
          type="primary"
          block
          loading={scanning}
          disabled={!file}
          onClick={runScan}
        >
          Run AI Detection
        </Button>

        {scannedOnce && detections.length === 0 && (
          <Alert
            type="info"
            showIcon
            message="No road damage detected above the confidence threshold."
          />
        )}

        {detections.length > 0 && (
          <List
            size="small"
            bordered
            header={
              <Typography.Text strong>
                Detected Candidates ({detections.length})
              </Typography.Text>
            }
            dataSource={detections}
            renderItem={(det, idx) => (
              <List.Item
                actions={[
                  <Button
                    key="log"
                    size="small"
                    type="primary"
                    icon={<PlusOutlined />}
                    loading={creatingIdx === idx}
                    onClick={() => createIncidentFromDetection(det, idx)}
                  >
                    Log Incident
                  </Button>,
                ]}
              >
                <Space>
                  <Tag color={CLASS_META[det.class_name]?.color || "blue"}>
                    {det.display_name}
                  </Tag>
                  <Typography.Text strong>
                    {Math.round(det.confidence * 100)}%
                  </Typography.Text>
                </Space>
              </List.Item>
            )}
          />
        )}
      </Space>
    </Modal>
  );
}
