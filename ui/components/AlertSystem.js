/**
 * RuView Alert System
 * Monitors vitals and system health — shows on-screen alerts with sound.
 * Runs entirely in the browser, no extra server needed.
 */

const ALERT_SOUNDS = {
  CRITICAL: 880,  // High-pitched beep (Hz)
  WARNING:  520,
  INFO:     330,
};

const ALERT_RULES = {
  SERVER_DOWN:        { level: "CRITICAL", message: "Server not responding — sensing stopped" },
  SIGNAL_LOST:        { level: "CRITICAL", message: "WiFi signal lost — sensor offline" },
  SIGNAL_DEGRADED:    { level: "WARNING",  message: "WiFi signal quality is poor" },
  FALL_DETECTED:      { level: "CRITICAL", message: "Possible fall detected — check immediately" },
  NO_BREATHING:       { level: "CRITICAL", message: "No breathing detected — check immediately" },
  BREATHING_TOO_SLOW: { level: "WARNING",  message: "Breathing rate is dangerously low" },
  BREATHING_TOO_FAST: { level: "WARNING",  message: "Breathing rate is abnormally high" },
  HEART_RATE_HIGH:    { level: "CRITICAL", message: "Heart rate is dangerously high" },
  HEART_RATE_LOW:     { level: "WARNING",  message: "Heart rate is abnormally low" },
  NO_MOVEMENT:        { level: "WARNING",  message: "No movement detected for extended time" },
};

const THRESHOLDS = {
  breathingMin: 6,    // BPM
  breathingMax: 30,
  heartMin:     40,
  heartMax:     130,
  signalMin:    0.2,  // 20% quality
  noMovementMs: 120000, // 2 minutes
  confidenceMin: 0.4,
};

export class AlertSystem {
  constructor() {
    this.audioCtx   = null;
    this.soundOn    = true;
    this.active     = new Map();   // alertType → { element, timestamp }
    this.cooldowns  = new Map();   // alertType → lastFiredMs
    this.cooldownMs = 60000;       // 1 minute between repeated alerts
    this.lastPresenceMs = Date.now();
    this.pollInterval   = null;
    this.container      = null;
    this.serverOk       = true;
    this.consecutiveFails = 0;
  }

  // ── Initialise UI ──────────────────────────────────────────────────────────

  init() {
    this._injectStyles();
    this._buildContainer();
    this._buildControlBar();
    this._requestBrowserPermission();
    this.start();
  }

  _injectStyles() {
    if (document.getElementById("ruview-alert-styles")) return;
    const style = document.createElement("style");
    style.id = "ruview-alert-styles";
    style.textContent = `
      #ruview-alert-container {
        position: fixed;
        top: 16px;
        right: 16px;
        z-index: 9999;
        display: flex;
        flex-direction: column;
        gap: 10px;
        max-width: 360px;
        pointer-events: none;
      }
      .ruview-alert {
        display: flex;
        align-items: flex-start;
        gap: 12px;
        padding: 14px 16px;
        border-radius: 10px;
        background: rgba(15,20,30,0.95);
        border-left: 4px solid #718096;
        box-shadow: 0 4px 20px rgba(0,0,0,0.5);
        color: #e2e8f0;
        font-family: system-ui, sans-serif;
        font-size: 14px;
        pointer-events: all;
        animation: ruview-slide-in 0.3s ease;
        position: relative;
      }
      .ruview-alert.CRITICAL { border-color: #fc8181; background: rgba(30,10,10,0.97); }
      .ruview-alert.CRITICAL.pulse { animation: ruview-pulse 1s infinite; }
      .ruview-alert.WARNING  { border-color: #f6ad55; background: rgba(30,20,5,0.97); }
      .ruview-alert.INFO     { border-color: #68d391; background: rgba(5,25,15,0.97); }
      .ruview-alert-icon     { font-size: 22px; line-height: 1; flex-shrink: 0; }
      .ruview-alert-body     { flex: 1; }
      .ruview-alert-title    { font-weight: 700; margin-bottom: 2px; }
      .ruview-alert-msg      { color: #a0aec0; font-size: 13px; }
      .ruview-alert-time     { color: #4a5568; font-size: 11px; margin-top: 4px; }
      .ruview-alert-close    {
        background: none; border: none; color: #4a5568; font-size: 18px;
        cursor: pointer; padding: 0; line-height: 1; flex-shrink: 0;
        position: absolute; top: 8px; right: 10px;
      }
      .ruview-alert-close:hover { color: #e2e8f0; }

      #ruview-alert-bar {
        position: fixed;
        bottom: 16px;
        right: 16px;
        z-index: 9998;
        display: flex;
        align-items: center;
        gap: 8px;
        background: rgba(15,20,30,0.9);
        border: 1px solid #2d3748;
        border-radius: 24px;
        padding: 6px 14px;
        font-size: 12px;
        color: #a0aec0;
        font-family: system-ui, sans-serif;
        cursor: pointer;
        user-select: none;
      }
      #ruview-alert-bar .dot {
        width: 8px; height: 8px; border-radius: 50%;
        background: #68d391; animation: ruview-blink 2s infinite;
      }
      #ruview-alert-bar .dot.warn  { background: #f6ad55; }
      #ruview-alert-bar .dot.crit  { background: #fc8181; animation: ruview-blink 0.6s infinite; }

      @keyframes ruview-slide-in {
        from { opacity:0; transform: translateX(30px); }
        to   { opacity:1; transform: translateX(0); }
      }
      @keyframes ruview-pulse {
        0%,100% { box-shadow: 0 4px 20px rgba(252,129,129,0.3); }
        50%      { box-shadow: 0 4px 30px rgba(252,129,129,0.8); }
      }
      @keyframes ruview-blink {
        0%,100% { opacity:1; }
        50%      { opacity:0.3; }
      }
    `;
    document.head.appendChild(style);
  }

  _buildContainer() {
    this.container = document.createElement("div");
    this.container.id = "ruview-alert-container";
    document.body.appendChild(this.container);
  }

  _buildControlBar() {
    const bar = document.createElement("div");
    bar.id = "ruview-alert-bar";
    bar.innerHTML = `<div class="dot" id="ruview-status-dot"></div>
                     <span id="ruview-status-text">Monitoring active</span>
                     <span style="margin-left:8px;opacity:0.5">|</span>
                     <span id="ruview-sound-btn" title="Toggle sound">🔊</span>`;
    document.body.appendChild(bar);

    document.getElementById("ruview-sound-btn").addEventListener("click", (e) => {
      e.stopPropagation();
      this.soundOn = !this.soundOn;
      document.getElementById("ruview-sound-btn").textContent = this.soundOn ? "🔊" : "🔇";
    });
  }

  _requestBrowserPermission() {
    if ("Notification" in window && Notification.permission === "default") {
      Notification.requestPermission();
    }
  }

  // ── Polling ────────────────────────────────────────────────────────────────

  start(intervalMs = 5000) {
    this._poll();
    this.pollInterval = setInterval(() => this._poll(), intervalMs);
  }

  stop() {
    if (this.pollInterval) clearInterval(this.pollInterval);
  }

  async _poll() {
    const serverOk = await this._checkServer();
    if (serverOk) {
      await this._checkVitals();
    }
  }

  async _checkServer() {
    try {
      const res = await fetch("/health", { signal: AbortSignal.timeout(3000) });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      this.consecutiveFails = 0;
      if (!this.serverOk) {
        this.serverOk = true;
        this._clearAlert("SERVER_DOWN");
        this._showAlert("INFO", "Server Recovered", "RuView sensing server is back online", {});
        this._updateStatusDot("ok");
      }
      return true;
    } catch {
      this.consecutiveFails++;
      if (this.consecutiveFails >= 3) {
        this.serverOk = false;
        this._fire("SERVER_DOWN", {});
        this._updateStatusDot("crit");
      }
      return false;
    }
  }

  async _checkVitals() {
    try {
      const res  = await fetch("/api/v1/sensing/latest", { signal: AbortSignal.timeout(3000) });
      if (!res.ok) return;
      const data = await res.json();

      const vitals  = data.vital_signs || {};
      const cls     = data.classification || {};
      const persons = data.persons || [];

      const br     = vitals.breathing_rate_bpm;
      const hr     = vitals.heart_rate_bpm;
      const brConf = vitals.breathing_confidence || 0;
      const hrConf = vitals.heartbeat_confidence || 0;
      const sq     = vitals.signal_quality ?? 1;
      const present = cls.presence ?? false;

      // Signal quality
      if (sq < THRESHOLDS.signalMin) {
        this._fire("SIGNAL_DEGRADED", { quality: `${(sq * 100).toFixed(0)}%` });
        this._updateStatusDot("warn");
      } else {
        this._clearAlert("SIGNAL_DEGRADED");
      }

      // Presence / no movement
      if (present) {
        this.lastPresenceMs = Date.now();
        this._clearAlert("NO_MOVEMENT");
      } else {
        const stillMs = Date.now() - this.lastPresenceMs;
        if (stillMs > THRESHOLDS.noMovementMs) {
          this._fire("NO_MOVEMENT", { stillFor: `${Math.round(stillMs / 60000)}min` });
        }
      }

      // Fall detection (head near floor = small vertical height ratio)
      for (const person of persons) {
        const kps  = Object.fromEntries((person.keypoints || []).map(k => [k.name, k]));
        const nose = kps.nose?.y ?? 0;
        const ankle = kps.left_ankle?.y ?? kps.right_ankle?.y ?? 0;
        if (ankle > 0 && nose > 0) {
          const ratio = Math.abs(nose - ankle) / Math.max(ankle, 1);
          if (ratio < 0.15 && person.confidence > 0.5) {
            this._fire("FALL_DETECTED", { confidence: `${(person.confidence * 100).toFixed(0)}%` });
          }
        }
      }

      // Breathing
      if (br != null && brConf > THRESHOLDS.confidenceMin) {
        if (br < 3) {
          this._fire("NO_BREATHING",       { bpm: br.toFixed(1) });
        } else if (br < THRESHOLDS.breathingMin) {
          this._fire("BREATHING_TOO_SLOW", { bpm: br.toFixed(1) });
        } else if (br > THRESHOLDS.breathingMax) {
          this._fire("BREATHING_TOO_FAST", { bpm: br.toFixed(1) });
        } else {
          this._clearAlert("BREATHING_TOO_SLOW");
          this._clearAlert("BREATHING_TOO_FAST");
          this._clearAlert("NO_BREATHING");
        }
      }

      // Heart rate
      if (hr != null && hrConf > THRESHOLDS.confidenceMin) {
        if (hr < THRESHOLDS.heartMin) {
          this._fire("HEART_RATE_LOW",  { bpm: hr.toFixed(1), min: THRESHOLDS.heartMin });
        } else if (hr > THRESHOLDS.heartMax) {
          this._fire("HEART_RATE_HIGH", { bpm: hr.toFixed(1), max: THRESHOLDS.heartMax });
        } else {
          this._clearAlert("HEART_RATE_LOW");
          this._clearAlert("HEART_RATE_HIGH");
        }
      }

      // Update status dot
      const hasCrit = [...this.active.keys()].some(k => ALERT_RULES[k]?.level === "CRITICAL");
      const hasWarn = [...this.active.keys()].some(k => ALERT_RULES[k]?.level === "WARNING");
      this._updateStatusDot(hasCrit ? "crit" : hasWarn ? "warn" : "ok");

    } catch { /* network error already handled by _checkServer */ }
  }

  // ── Fire / Clear ───────────────────────────────────────────────────────────

  _fire(alertType, data) {
    const rule = ALERT_RULES[alertType];
    if (!rule) return;

    const now = Date.now();
    const last = this.cooldowns.get(alertType) || 0;
    if (now - last < this.cooldownMs) return; // still in cooldown
    this.cooldowns.set(alertType, now);

    const detail = Object.entries(data).map(([k, v]) => `${k}: ${v}`).join(" · ");
    const title  = alertType.replace(/_/g, " ");
    this._showAlert(rule.level, title, rule.message, data, alertType);
    this._playSound(rule.level);
    this._sendBrowserNotification(rule.level, title, rule.message + (detail ? ` (${detail})` : ""));
  }

  _clearAlert(alertType) {
    const entry = this.active.get(alertType);
    if (entry && entry.element) {
      entry.element.style.animation = "none";
      entry.element.style.opacity   = "0";
      entry.element.style.transform = "translateX(30px)";
      entry.element.style.transition = "all 0.3s ease";
      setTimeout(() => entry.element.remove(), 350);
    }
    this.active.delete(alertType);
  }

  // ── Show on-screen alert card ──────────────────────────────────────────────

  _showAlert(level, title, message, data, alertType = null) {
    // Remove existing card for same alert type
    if (alertType) this._clearAlert(alertType);

    const icon = { CRITICAL: "🚨", WARNING: "⚠️", INFO: "✅" }[level] || "ℹ️";
    const detail = Object.entries(data).map(([k, v]) => `<b>${k}</b>: ${v}`).join(" &nbsp;·&nbsp; ");
    const time   = new Date().toLocaleTimeString();

    const card = document.createElement("div");
    card.className = `ruview-alert ${level}${level === "CRITICAL" ? " pulse" : ""}`;
    card.innerHTML = `
      <div class="ruview-alert-icon">${icon}</div>
      <div class="ruview-alert-body">
        <div class="ruview-alert-title">${title}</div>
        <div class="ruview-alert-msg">${message}</div>
        ${detail ? `<div class="ruview-alert-msg" style="margin-top:4px">${detail}</div>` : ""}
        <div class="ruview-alert-time">${time}</div>
      </div>
      <button class="ruview-alert-close" title="Dismiss">✕</button>
    `;

    card.querySelector(".ruview-alert-close").addEventListener("click", () => {
      if (alertType) this._clearAlert(alertType);
      else card.remove();
    });

    this.container.appendChild(card);

    if (alertType) {
      this.active.set(alertType, { element: card, timestamp: Date.now() });
    }

    // Auto-dismiss INFO alerts after 8s
    if (level === "INFO") {
      setTimeout(() => {
        if (card.parentNode) card.remove();
      }, 8000);
    }
  }

  // ── Sound ──────────────────────────────────────────────────────────────────

  _playSound(level) {
    if (!this.soundOn) return;
    try {
      if (!this.audioCtx) {
        this.audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      }
      const ctx = this.audioCtx;

      const beepCount = level === "CRITICAL" ? 3 : 1;
      const freq      = ALERT_SOUNDS[level] || 440;

      for (let i = 0; i < beepCount; i++) {
        const osc  = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.connect(gain);
        gain.connect(ctx.destination);

        osc.type      = "sine";
        osc.frequency.value = freq;
        gain.gain.setValueAtTime(0.4, ctx.currentTime + i * 0.4);
        gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + i * 0.4 + 0.25);

        osc.start(ctx.currentTime + i * 0.4);
        osc.stop(ctx.currentTime  + i * 0.4 + 0.3);
      }
    } catch (e) {
      console.warn("Alert sound failed:", e);
    }
  }

  // ── Browser OS notification ────────────────────────────────────────────────

  _sendBrowserNotification(level, title, body) {
    if (!("Notification" in window) || Notification.permission !== "granted") return;
    if (level === "INFO") return; // don't spam OS notifications for info
    try {
      new Notification(`RuView: ${title}`, {
        body,
        icon:    "/ui/assets/icon.png",
        badge:   "/ui/assets/icon.png",
        tag:     title,
        requireInteraction: level === "CRITICAL",
      });
    } catch { /* silent fail */ }
  }

  // ── Helpers ────────────────────────────────────────────────────────────────

  _updateStatusDot(state) {
    const dot  = document.getElementById("ruview-status-dot");
    const text = document.getElementById("ruview-status-text");
    if (!dot || !text) return;
    dot.className = "dot" + (state === "crit" ? " crit" : state === "warn" ? " warn" : "");
    text.textContent = state === "crit" ? "Critical alert" : state === "warn" ? "Warning active" : "Monitoring active";
  }
}

// Auto-initialise when imported
export const alertSystem = new AlertSystem();
