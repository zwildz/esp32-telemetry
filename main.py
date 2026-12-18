import os
from collections import deque
from datetime import datetime, timezone
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

DEVICE_KEY = os.getenv("DEVICE_KEY", "esp32_wzy7t7q74js7rdzm")
app = FastAPI()

latest_reading: dict | None = None
history: deque[dict] = deque(maxlen=50)


class TelemetryPayload(BaseModel):
    temperature: float
    humidity: float


@app.post("/api/ingest")
def ingest(payload: TelemetryPayload, x_device_key: str | None = Header(default=None)):
    global latest_reading
    if x_device_key != DEVICE_KEY:
        raise HTTPException(status_code=401, detail="Invalid device key")

    reading = {
        "temperature": payload.temperature,
        "humidity": payload.humidity,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    latest_reading = reading
    history.append(reading)
    return {"status": "ok"}


@app.get("/api/latest")
def get_latest():
    return {
        "latest": latest_reading,
        "history": list(history),
    }


@app.get("/", response_class=HTMLResponse)
def dashboard():
    return """<!doctype html>
<html lang="th">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>ESP32 Telemetry Dashboard</title>
  <style>
    :root {
      --bg: #0f172a;
      --card: #1e293b;
      --text: #f8fafc;
      --muted: #94a3b8;
      --accent: #38bdf8;
      --border: #334155;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: system-ui, -apple-system, sans-serif;
      background: var(--bg);
      color: var(--text);
      padding: 24px;
    }
    .container { max-width: 820px; margin: 0 auto; }
    h1 { margin: 0 0 8px; font-size: 1.6rem; }
    .sub { color: var(--muted); margin-bottom: 20px; font-size: 0.95rem; }
    .grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 16px;
      margin-bottom: 24px;
    }
    .card {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 20px;
    }
    .label { color: var(--muted); font-size: 0.85rem; }
    .value { font-size: 2.2rem; font-weight: 700; margin-top: 6px; color: var(--accent); }
    table {
      width: 100%;
      border-collapse: collapse;
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 14px;
      overflow: hidden;
    }
    th, td {
      padding: 12px 14px;
      text-align: left;
      border-bottom: 1px solid var(--border);
      font-size: 0.9rem;
    }
    th { color: var(--muted); font-weight: 600; }
    tr:last-child td { border-bottom: none; }
  </style>
</head>
<body>
  <div class="container">
    <h1>ESP32 Sensor Dashboard</h1>
    <div class="sub" id="status">กำลังโหลดข้อมูล...</div>

    <div class="grid">
      <div class="card">
        <div class="label">อุณหภูมิ (Temperature)</div>
        <div class="value" id="temp">-- °C</div>
      </div>
      <div class="card">
        <div class="label">ความชื้น (Humidity)</div>
        <div class="value" id="hum">-- %</div>
      </div>
    </div>

    <table>
      <thead>
        <tr>
          <th>เวลา (UTC)</th>
          <th>อุณหภูมิ (°C)</th>
          <th>ความชื้น (%)</th>
        </tr>
      </thead>
      <tbody id="history-body">
        <tr><td colspan="3">ยังไม่มีข้อมูล</td></tr>
      </tbody>
    </table>
  </div>

  <script>
    async function refreshData() {
      try {
        const res = await fetch("/api/latest", { cache: "no-store" });
        const data = await res.json();
        const statusEl = document.getElementById("status");
        const tempEl = document.getElementById("temp");
        const humEl = document.getElementById("hum");
        const bodyEl = document.getElementById("history-body");

        if (!data.latest) {
          statusEl.textContent = "รอรับข้อมูลจาก ESP32...";
          return;
        }

        tempEl.textContent = `${data.latest.temperature.toFixed(1)} °C`;
        humEl.textContent = `${data.latest.humidity.toFixed(1)} %`;
        statusEl.textContent = `อัปเดตล่าสุด: ${data.latest.updated_at}`;

        const rows = [...data.history].reverse().map(item => `
          <tr>
            <td>${item.updated_at}</td>
            <td>${item.temperature.toFixed(1)}</td>
            <td>${item.humidity.toFixed(1)}</td>
          </tr>
        `).join("");

        bodyEl.innerHTML = rows || '<tr><td colspan="3">ยังไม่มีข้อมูล</td></tr>';
      } catch (err) {
        document.getElementById("status").textContent = "เชื่อมต่อเซิร์ฟเวอร์ไม่ได้";
      }
    }

    refreshData();
    setInterval(refreshData, 3000);
  </script>
</body>
</html>
"""