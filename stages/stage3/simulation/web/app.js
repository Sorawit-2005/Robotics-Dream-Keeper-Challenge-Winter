"use strict";

const $ = (id) => document.getElementById(id);
const stages = {
  idle: {
    title: "พร้อมเริ่ม", help: "เริ่มสำรวจพื้นที่จำลองเพื่อสร้างแผนที่",
    badge: "รอเริ่ม", tone: "neutral", action: "เริ่มสร้างแผนที่", endpoint: "/api/map/start",
  },
  mapping: {
    title: "กำลังสร้างแผนที่", help: "ติดตามเส้นทางและความคืบหน้าของการสำรวจ",
    badge: "กำลังสำรวจ", tone: "good", action: "กำลังสำรวจพื้นที่", endpoint: null,
  },
  review: {
    title: "รอคุณยืนยันแผนที่", help: "ตรวจเส้นทางบนแผนที่ แล้วกดยืนยันเพื่อเปิด YOLO จำลอง",
    badge: "รอยืนยัน", tone: "warn", action: "ยืนยันแผนที่และเปิด YOLO", endpoint: "/api/map/approve",
  },
  monitoring: {
    title: "กำลังเฝ้าระวัง", help: "ระบบจำลองการตรวจจับอาวุธและติดตามวัตถุกำลังทำงาน",
    badge: "ยืนยันแล้ว", tone: "good", action: "จำลองเหตุอีกครั้ง", endpoint: "/api/event",
  },
};

const labels = {
  recording: "กำลังบันทึก", encoding: "กำลังสร้างไฟล์", ready: "เปิดดูได้",
  failed: "สร้างคลิปไม่สำเร็จ", interrupted: "การบันทึกขาดช่วง",
};
const dateFormat = new Intl.DateTimeFormat("th-TH", {
  day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit", second: "2-digit",
});

let current = null;
let connected = false;
let changing = false;
let requestGeneration = 0;
let eventsKey = "";
let mapKey = "";
let lastEventIds = null;
let activeEvent = null;
let audioContext = null;
let sound = true;

function text(id, value) {
  const element = $(id);
  if (element.textContent !== value) element.textContent = value;
}

function badge(id, value, tone) {
  const element = $(id);
  element.dataset.tone = tone;
  if (element.lastElementChild.textContent !== value) element.lastElementChild.textContent = value;
}

function isRecording(event) {
  return event.status === "recording" || event.status === "encoding";
}

function unlockSound() {
  const Context = window.AudioContext || window.webkitAudioContext;
  if (!sound || !Context) return;
  if (!audioContext) audioContext = new Context();
  if (audioContext.state === "suspended") audioContext.resume().catch(() => {});
}

function beep() {
  if (!sound || !audioContext || audioContext.state !== "running") return;
  for (const offset of [0, 0.23]) {
    const start = audioContext.currentTime + offset;
    const oscillator = audioContext.createOscillator();
    const volume = audioContext.createGain();
    oscillator.frequency.value = 740;
    oscillator.connect(volume);
    volume.connect(audioContext.destination);
    volume.gain.setValueAtTime(0.0001, start);
    volume.gain.exponentialRampToValueAtTime(0.08, start + 0.025);
    volume.gain.exponentialRampToValueAtTime(0.0001, start + 0.16);
    oscillator.start(start);
    oscillator.stop(start + 0.17);
  }
}

function drawMap(plan, progress) {
  const ctx = $("map").getContext("2d");
  ctx.fillStyle = "#101a28";
  ctx.fillRect(0, 0, plan.width, plan.height);
  for (let x = 0; x <= plan.width; x += 25) {
    ctx.strokeStyle = x % 100 === 0 ? "#27384c" : "#1c2a3c";
    line(ctx, [[x, 0], [x, plan.height]], 1);
  }
  for (let y = 0; y <= plan.height; y += 25) {
    ctx.strokeStyle = y % 100 === 0 ? "#27384c" : "#1c2a3c";
    line(ctx, [[0, y], [plan.width, y]], 1);
  }

  const tones = ["#1e3044", "#222e40", "#243449", "#1a2b3d"];
  plan.rooms.forEach(({ bounds: [x0, y0, x1, y1] }, index) => {
    ctx.fillStyle = tones[index];
    ctx.fillRect(x0, y0, x1 - x0, y1 - y0);
  });
  ctx.strokeStyle = "#7089a1";
  line(ctx, [[132, 470], [132, 92], [865, 92], [865, 470], [132, 470]], 5);
  for (const wall of [
    [[540, 92], [540, 150]], [[540, 234], [540, 343]], [[132, 343], [282, 343]],
    [[366, 343], [690, 343]], [[772, 343], [865, 343]],
    [[406, 343], [406, 374]], [[406, 435], [406, 470]],
  ]) line(ctx, wall, 4);

  ctx.strokeStyle = "#465f78";
  ctx.lineWidth = 2;
  for (const [x, y, width, height] of [
    [168, 187, 60, 107], [237, 254, 94, 47], [419, 111, 85, 27],
    [565, 111, 33, 142], [783, 110, 55, 70], [670, 227, 94, 37],
    [147, 365, 43, 75], [795, 358, 50, 30],
  ]) {
    ctx.fillStyle = "#263b51";
    ctx.fillRect(x, y, width, height);
    ctx.strokeRect(x, y, width, height);
  }
  ctx.fillStyle = "#afc3d7";
  ctx.font = "500 27px Tahoma, sans-serif";
  const labelOffsets = [23, 73, 66, 23];
  plan.rooms.forEach(({ name, bounds: [x, y] }, index) => {
    ctx.fillText(name, x + labelOffsets[index], y + 45);
  });

  if (progress > 0) {
    ctx.fillStyle = "#5cb39f88";
    for (let i = 0; i < 125 * progress / 100; i++) {
      const x = 147 + ((i * 373) % 703);
      const y = 108 + ((i * 277) % 345);
      ctx.fillRect(x, y, 2.5, 2.5);
    }
  }
  const position = (plan.route.length - 1) * progress / 100;
  const index = Math.floor(position);
  const [x, y] = plan.route[index];
  const [nextX, nextY] = plan.route[index + 1] || plan.route[index];
  const currentPoint = [x + (nextX - x) * (position - index), y + (nextY - y) * (position - index)];
  const explored = [...plan.route.slice(0, index + 1), currentPoint];
  ctx.strokeStyle = "#65e2c1";
  ctx.lineJoin = "round";
  ctx.lineCap = "round";
  line(ctx, explored, 4);

  ctx.fillStyle = "#65e2c133";
  ctx.beginPath();
  ctx.arc(...currentPoint, 20, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "#65e2c1";
  ctx.beginPath();
  ctx.arc(...currentPoint, 8, 0, Math.PI * 2);
  ctx.fill();
}

function line(ctx, points, width) {
  ctx.beginPath();
  ctx.lineWidth = width;
  ctx.moveTo(...points[0]);
  points.slice(1).forEach(([x, y]) => ctx.lineTo(x, y));
  ctx.stroke();
}

function setDetectionBox() {
  if (!activeEvent) return;
  const camera = $("camera");
  const image = camera.querySelector("img");
  const ratio = image.naturalWidth > 0 ? image.naturalWidth / image.naturalHeight : 16 / 9;
  const width = Math.max(camera.clientWidth, camera.clientHeight * ratio);
  const height = width / ratio;
  const [x0, y0, x1, y1] = activeEvent.box;
  Object.assign($("detection-box").style, {
    left: `${(camera.clientWidth - width) / 2 + x0 * width}px`,
    top: `${(camera.clientHeight - height) / 2 + y0 * height}px`,
    width: `${(x1 - x0) * width}px`,
    height: `${(y1 - y0) * height}px`,
  });
}

function viewClip(event) {
  text("clip-title", `คลิปจำลอง · ${event.label}`);
  $("clip-video").src = event.clip_url;
  $("clip-download").href = event.clip_url;
  $("clip-download").download = `${event.id}.mp4`;
  $("clip-dialog").showModal();
  $("clip-video").play().catch(() => {});
}

function cell(tag, value, cssClass) {
  const element = document.createElement(tag);
  if (cssClass) element.className = cssClass;
  element.textContent = value;
  return element;
}

function renderEvents(events) {
  const key = events.map(({ id, status }) => `${id}:${status}`).join("|");
  if (key === eventsKey) return;
  eventsKey = key;
  const list = $("events");
  list.replaceChildren();
  $("event-empty").hidden = Boolean(events.length);
  text("event-count", `${events.length} เหตุการณ์`);
  for (const event of events) {
    const row = document.createElement("article");
    const title = document.createElement("div");
    title.append(cell("p", `${event.label} · ${Math.round(event.confidence * 100)}%`, "event-title"));
    title.append(cell("p", event.id, "mono event-id"));
    const time = cell("time", dateFormat.format(new Date(event.created_at)), "secondary-text");
    time.dateTime = event.created_at;
    row.append(title, time, cell("span", labels[event.status], `event-status ${event.status === "ready" ? "" : "pending"}`));
    if (event.clip_url) {
      const play = cell("button", "เปิดคลิป", "button secondary");
      play.type = "button";
      play.addEventListener("click", () => viewClip(event));
      row.append(play);
    }
    list.append(row);
  }
}

function render() {
  badge("connection", connected ? "เชื่อมต่อแล้ว" : "ขาดการเชื่อมต่อ", connected ? "good" : "warn");
  if (!current) return;

  const info = stages[current.stage];
  const monitoring = current.stage === "monitoring";
  const canCommand = connected && current.can_control;
  const active = current.events.find(isRecording);
  activeEvent = monitoring && active?.map_id === current.map?.id ? active : null;
  text("stage-title", info.title);
  text("stage-help", info.help);
  text("detector-state", monitoring ? "กำลังตรวจจับ" : "รอแผนที่");
  text("tracking-state", monitoring ? "ทำงาน" : "พัก");
  text("clip-state", active ? labels[active.status] : "พร้อม");
  text("map-id", current.map?.id || "ผังจำลอง");
  text("map-readout", `${current.map_progress}%`);
  text("progress-value", `${current.map_progress}%`);
  $("progress").value = current.map_progress;
  badge("map-badge", info.badge, info.tone);
  badge("camera-badge", monitoring ? "กำลังวิเคราะห์" : "พัก", monitoring ? "good" : "neutral");
  $("camera").classList.toggle("paused", !monitoring);

  $("primary-action").hidden = !current.can_control;
  $("primary-action").disabled = changing || !canCommand || !info.endpoint || (monitoring && Boolean(active));
  text("primary-action", info.action);
  $("secondary-action").hidden = !current.can_control || !["review", "monitoring"].includes(current.stage);
  $("secondary-action").disabled = changing || !canCommand;
  $("viewer-badge").hidden = current.can_control;
  $("read-only-note").hidden = current.can_control;
  $("detection-box").hidden = !activeEvent;
  $("notice").hidden = !active;
  if (activeEvent) {
    text("detection-label", `${activeEvent.label} ${Math.round(activeEvent.confidence * 100)}%`);
    setDetectionBox();
  }
  if (active) text("notice", `แจ้งเตือนจำลอง · ตรวจพบ ${active.label} · ${labels[active.status]}`);

  const steps = [...document.querySelectorAll("[data-step]")];
  const stepIndex = steps.findIndex((item) => item.dataset.step === current.stage);
  steps.forEach((item, index) => {
    item.classList.toggle("current", index === stepIndex);
    item.classList.toggle("done", index < stepIndex);
    if (index === stepIndex) item.setAttribute("aria-current", "step");
    else item.removeAttribute("aria-current");
  });

  const key = `${current.map?.id}/${current.map_progress}`;
  if (key !== mapKey) {
    mapKey = key;
    drawMap(current.floor_plan, current.map_progress);
  }
  renderEvents(current.events);
}

function applyStatus(next) {
  if (lastEventIds && next.events.some((event) => isRecording(event) && !lastEventIds.has(event.id))) {
    beep();
  }
  lastEventIds = new Set(next.events.map((event) => event.id));
  current = next;
  connected = true;
  render();
}

async function refresh() {
  const generation = requestGeneration;
  try {
    if (!changing) {
      const response = await fetch("/api/status", { signal: AbortSignal.timeout(4000) });
      if (!response.ok) throw new Error("Connection failed");
      const next = await response.json();
      if (generation === requestGeneration && !changing) applyStatus(next);
    }
  } catch {
    if (generation === requestGeneration && !changing) {
      connected = false;
      render();
    }
  } finally {
    window.setTimeout(refresh, 550);
  }
}

async function send(endpoint) {
  if (!endpoint || changing) return;
  unlockSound();
  changing = true;
  requestGeneration++;
  $("action-error").hidden = true;
  render();
  try {
    const response = await fetch(endpoint, { method: "POST", signal: AbortSignal.timeout(4000) });
    if (!response.ok) throw new Error("Action unavailable");
    applyStatus(await response.json());
  } catch {
    text("action-error", "สั่งงานไม่สำเร็จ กรุณาตรวจสถานะแล้วลองใหม่");
    $("action-error").hidden = false;
  } finally {
    changing = false;
    render();
  }
}

$("primary-action").addEventListener("click", () => send(stages[current?.stage]?.endpoint));
$("secondary-action").addEventListener("click", () => send("/api/map/start"));
$("sound-toggle").addEventListener("click", () => {
  sound = !sound;
  $("sound-toggle").setAttribute("aria-pressed", String(sound));
  text("sound-toggle", `เสียงแจ้งเตือน ${sound ? "เปิด" : "ปิด"}`);
  unlockSound();
});
$("clip-dialog").addEventListener("close", () => $("clip-video").pause());
new ResizeObserver(setDetectionBox).observe($("camera"));
refresh();
