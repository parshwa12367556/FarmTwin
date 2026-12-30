import { useEffect, useState } from "react";
import { api, getDeviceSecret, saveDeviceSecret } from "../api";
import type { GenericRecord } from "../types";
import { ErrorBanner, SelectField, TextField } from "./ui";

export interface DeviceAuth {
  deviceId: string;
  deviceSecret: string;
}

/** Device telemetry/command endpoints require X-Device-Id + X-Device-Secret, not a user bearer token. */
export function useDeviceAuth() {
  const [devices, setDevices] = useState<GenericRecord[]>([]);
  const [deviceId, setDeviceId] = useState("");
  const [secret, setSecret] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  async function reload() {
    setLoading(true);
    try {
      const res = await api.devices(100);
      setDevices(res.items || []);
      setError("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load devices");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { void reload(); }, []);

  function choose(id: string) {
    setDeviceId(id);
    setSecret(getDeviceSecret(id));
  }

  function updateSecret(value: string) {
    setSecret(value);
    if (deviceId) saveDeviceSecret(deviceId, value);
  }

  return {
    devices, deviceId, choose, secret, updateSecret, error, loading, reload,
    options: [
      { value: "", label: loading ? "Loading devices…" : "Select a registered device…" },
      ...devices.map((d) => ({ value: String(d.device_id), label: `${d.name ?? d.device_id} (${d.device_id})` })),
    ],
    auth: (): DeviceAuth | null => deviceId && secret ? { deviceId, deviceSecret: secret } : null,
  };
}

export function DeviceAuthFields({
  deviceId, choose, secret, updateSecret, options, required = true,
}: {
  deviceId: string;
  choose: (id: string) => void;
  secret: string;
  updateSecret: (v: string) => void;
  options: Array<{ value: string; label: string }>;
  required?: boolean;
}) {
  return (
    <>
      <SelectField label="Device" value={deviceId} onChange={choose} required={required} options={options} />
      <TextField label="Device secret (X-Device-Secret)" type="password" value={secret}
        onChange={updateSecret} required={required} autoComplete="off"
        hint="One-time secret shown at device registration. Stored only for this browser session." />
    </>
  );
}

export function DeviceAuthError({ message }: { message: string }) {
  return <ErrorBanner message={message} />;
}
