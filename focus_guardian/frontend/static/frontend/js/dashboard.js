// ─── State ────────────────────────────────────────────────────────────────────
let focusChart;
let appChart;
let musicTracks = [];
let musicIndex = -1;
let musicPlaying = false;
let musicAutoplay = true;
let browserBlockKeywords = [];
const TODO_KEY = "fg-study-todos";
const POMODORO_STATE_KEY = "fg-pomodoro-state";
let pomodoroTimer = null;
let studyTodos = [];
const ACTIVE_TAB_KEY = "fg-active-tab";
let lastRefreshTime = null;
let refreshIntervalId = null;

// ─── Focus Ring ───────────────────────────────────────────────────────────────
function drawFocusRing(score) {
  const fill = document.getElementById("focusRingFill");
  const numEl = document.getElementById("currentScore");
  if (!fill || !numEl) return;
  const pct = Math.max(0, Math.min(100, score));
  const circumference = 314; // 2π × 50
  const offset = circumference - (pct / 100) * circumference;
  fill.style.strokeDashoffset = offset;
  // Color: green → yellow → red based on score
  if (pct >= 70) fill.style.stroke = "#7ec98f";
  else if (pct >= 45) fill.style.stroke = "#f0c96e";
  else fill.style.stroke = "#e07a7a";
  numEl.textContent = pct.toFixed(0);
}

// ─── XAI Card ─────────────────────────────────────────────────────────────────
function renderXAICard(latestActivity) {
  const kwEl = document.getElementById("xaiKwVal");
  const idleEl = document.getElementById("xaiIdleVal");
  const swEl = document.getElementById("xaiSwitchVal");
  const kwBar = document.getElementById("xaiKwBar");
  const idleBar = document.getElementById("xaiIdleBar");
  const swBar = document.getElementById("xaiSwitchBar");
  const verdict = document.getElementById("xaiVerdictText");
  if (!kwEl || !idleEl || !swEl) return;

  if (!latestActivity) {
    if (verdict) verdict.textContent = "Waiting for monitoring data...";
    return;
  }

  const ks = Number(latestActivity.keyword_score || 0);
  const idt = Number(latestActivity.idle_time_seconds || 0);
  const asr = Number(latestActivity.app_switch_rate || 0);
  const dp = Number(latestActivity.distraction_probability || 0);

  // Keyword: higher is more focused
  const kwLabel = ks >= 0.7 ? "Strong study signals" : ks >= 0.45 ? "Neutral content" : "Low study relevance";
  kwEl.textContent = `${kwLabel} (${(ks * 100).toFixed(0)}%)`;
  if (kwBar) kwBar.style.cssText = `width:${(ks * 100).toFixed(0)}%;background:${ks >= 0.6 ? "#7ec98f" : ks >= 0.4 ? "#f0c96e" : "#e07a7a"}`;

  // Idle: lower is better
  const idleLabel = idt < 10 ? "Active — you're typing!" : idt < 30 ? "Slightly idle" : "Long idle (away from keyboard?)";
  idleEl.textContent = `${idleLabel} (${idt.toFixed(1)}s)`;
  const idlePct = Math.min(100, (idt / 60) * 100);
  if (idleBar) idleBar.style.cssText = `width:${idlePct.toFixed(0)}%;background:${idt < 10 ? "#7ec98f" : idt < 30 ? "#f0c96e" : "#e07a7a"}`;

  // App switching: lower is better
  const asrPct = Math.min(100, asr * 100);
  const swLabel = asr < 0.2 ? "Stable — staying in one app" : asr < 0.45 ? "Some tab-hopping" : "High switch rate";
  swEl.textContent = `${swLabel} (${(asr * 100).toFixed(0)}%)`;
  if (swBar) swBar.style.cssText = `width:${asrPct.toFixed(0)}%;background:${asr < 0.2 ? "#7ec98f" : asr < 0.45 ? "#f0c96e" : "#e07a7a"}`;

  // Verdict
  const appName = (latestActivity.active_app || "").replace(/\s*\(\d+\)$/, "");
  if (dp < 0.35) {
    verdict.textContent = `You're in the zone! "${appName}" looks productive. Keep going 🌱`;
  } else if (dp < 0.65) {
    verdict.textContent = `Borderline focus on "${appName}" — watch the idle time and switching.`;
  } else {
    verdict.textContent = `Distraction detected on "${appName}". High idle + low keyword match flagged this.`;
  }
}

// ─── Session Summary ──────────────────────────────────────────────────────────
function renderSessionSummary(data) {
  const activity = data.recent_activity || [];
  const scoreValues = [...(data.focus_scores || [])].reverse().map(s => s.smoothed_score);
  const nudges = (data.interventions || []).length;

  const durationEl = document.getElementById("sessionDuration");
  const avgFocusEl = document.getElementById("sessionAvgFocus");
  const nudgesEl = document.getElementById("sessionNudges");
  const statusEl = document.getElementById("sessionStatus");

  // Duration: diff between first and last activity timestamp
  if (durationEl) {
    if (activity.length >= 2) {
      const first = new Date(activity[activity.length - 1].timestamp).getTime();
      const last = new Date(activity[0].timestamp).getTime();
      const mins = Math.round((last - first) / 60000);
      durationEl.querySelector("span").textContent = mins >= 60
        ? `${Math.floor(mins / 60)}h ${mins % 60}m`
        : `${mins}m`;
    } else {
      durationEl.querySelector("span").textContent = "—";
    }
  }

  // Avg focus
  if (avgFocusEl) {
    const avg = scoreValues.length
      ? scoreValues.reduce((a, b) => a + b, 0) / scoreValues.length
      : 0;
    avgFocusEl.querySelector("span").textContent = avg > 0 ? `${avg.toFixed(0)}` : "—";
  }

  // Nudges
  if (nudgesEl) nudgesEl.querySelector("span").textContent = nudges;

  // Status badge
  if (statusEl) {
    const latest = scoreValues.length ? scoreValues[scoreValues.length - 1] : 0;
    statusEl.textContent = latest >= 70 ? "Focused" : latest >= 45 ? "At Risk" : "Distracted";
    statusEl.className = "session-status-badge";
    if (latest >= 70) statusEl.classList.add("session-status-badge--good");
    else if (latest >= 45) statusEl.classList.add("session-status-badge--warn");
    else statusEl.classList.add("session-status-badge--bad");
  }
}

// ─── Refresh Indicator ────────────────────────────────────────────────────────
function updateRefreshIndicator() {
  const labelEl = document.getElementById("refreshLabel");
  const iconEl = document.getElementById("refreshIcon");
  if (!labelEl || !lastRefreshTime) return;
  const secs = Math.round((Date.now() - lastRefreshTime) / 1000);
  labelEl.textContent = secs < 5 ? "just updated" : `${secs}s ago`;
  if (iconEl) iconEl.classList.remove("spin");
}

function spinRefreshIcon() {
  const icon = document.getElementById("refreshIcon");
  if (!icon) return;
  icon.classList.add("spin");
  setTimeout(() => icon.classList.remove("spin"), 800);
}

// ─── Activity Log Cards ───────────────────────────────────────────────────────
function riskBadge(dp) {
  const pct = (dp * 100).toFixed(0);
  if (dp < 0.35) return `<span class="log-badge log-badge--good">Focused ${pct}%</span>`;
  if (dp < 0.65) return `<span class="log-badge log-badge--warn">At Risk ${pct}%</span>`;
  return `<span class="log-badge log-badge--bad">Distracted ${pct}%</span>`;
}

function renderActivityCards(activity) {
  const host = document.getElementById("activityCards");
  if (!host) return;
  if (!activity.length) {
    host.innerHTML = "<p class='log-empty'>No activity recorded yet. Start the monitor agent.</p>";
    return;
  }
  host.innerHTML = activity.slice(0, 20).map(a => {
    const dp = Number(a.distraction_probability || 0);
    const time = new Date(a.timestamp).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
    const appName = (a.active_app || "Unknown").replace(/\s*\(\d+\)$/, "");
    return `
      <div class="log-card log-card--activity">
        <div class="log-card__left">
          <div class="log-card__time">${time}</div>
          <div class="log-card__app" title="${a.active_app}">${appName}</div>
          <div class="log-card__meta">
            <span>idle ${Number(a.idle_time_seconds || 0).toFixed(1)}s</span>
            <span>kw ${(Number(a.keyword_score || 0) * 100).toFixed(0)}%</span>
            <span>sw ${(Number(a.app_switch_rate || 0) * 100).toFixed(0)}%</span>
          </div>
        </div>
        <div class="log-card__right">
          ${riskBadge(dp)}
        </div>
      </div>`;
  }).join("");
}

function renderInterventionCards(interventions) {
  const host = document.getElementById("interventionCards");
  if (!host) return;
  if (!interventions.length) {
    host.innerHTML = "<p class='log-empty'>No interventions logged yet. Great focus streak!</p>";
    return;
  }
  host.innerHTML = interventions.slice(0, 20).map(i => {
    const details = i.details || {};
    const dp = Number(details.distraction_probability || 0);
    const reasons = (details.trigger_reasons || []).join(", ") || "manual";
    const apps = (details.matched_apps || []).join(", ") || "—";
    const time = new Date(i.timestamp).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    const risk = (dp * 100).toFixed(0);
    return `
      <div class="log-card log-card--intervention">
        <div class="log-card__banner"></div>
        <div class="log-card__body">
          <div class="log-card__row">
            <span class="log-card__time">${time}</span>
            <span class="log-badge log-badge--bad">Risk ${risk}%</span>
          </div>
          <p class="log-card__msg">"${i.message || "Distraction detected"}"</p>
          <div class="log-card__meta">
            <span><i class="fa-solid fa-circle-exclamation"></i> ${reasons}</span>
            <span><i class="fa-solid fa-window-maximize"></i> ${apps}</span>
          </div>
        </div>
      </div>`;
  }).join("");
}

// ─── Charts ───────────────────────────────────────────────────────────────────
function createFocusChart(labels, values) {
  const ctx = document.getElementById("focusChart").getContext("2d");
  if (focusChart) focusChart.destroy();
  const lineGradient = ctx.createLinearGradient(0, 0, 0, 220);
  lineGradient.addColorStop(0, "rgba(143,122,223,0.40)");
  lineGradient.addColorStop(1, "rgba(143,122,223,0.05)");
  focusChart = new Chart(ctx, {
    type: "line",
    data: {
      labels,
      datasets: [{
        label: "Smoothed Focus Score",
        data: values,
        borderColor: "#8f7adf",
        backgroundColor: lineGradient,
        pointBackgroundColor: "#f4a4c8",
        pointBorderColor: "#ffffff",
        pointRadius: 3,
        pointHoverRadius: 5,
        borderWidth: 3,
        tension: 0.4,
        fill: true,
      }],
    },
    options: {
      responsive: true,
      plugins: { legend: { display: false } },
      scales: {
        y: {
          min: 0, max: 100,
          ticks: { stepSize: 20 },
          grid: { color: "rgba(143,122,223,0.16)" },
        },
        x: {
          grid: { display: false },
          ticks: { maxRotation: 0, autoSkip: true, maxTicksLimit: 7 },
        },
      },
    },
  });
}

function createAppChart(labels, values) {
  const ctx = document.getElementById("appChart").getContext("2d");
  if (appChart) appChart.destroy();
  const palette = ["#9f8dff", "#f4a4c8", "#b9eedf", "#ffc3a4", "#d7b8ff", "#9fd0ff", "#ffd9b0"];
  appChart = new Chart(ctx, {
    type: "doughnut",
    data: {
      labels,
      datasets: [{
        data: values,
        backgroundColor: labels.map((_, i) => palette[i % palette.length]),
        borderWidth: 2, borderColor: "#ffffff", hoverOffset: 4,
      }],
    },
    options: {
      cutout: "62%",
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: "#ffffff", titleColor: "#3f3352",
          bodyColor: "#3f3352", borderColor: "#b9a7ce", borderWidth: 1,
        },
      },
    },
  });
}

// ─── Helpers ──────────────────────────────────────────────────────────────────
function average(values) {
  if (!values.length) return 0;
  return values.reduce((acc, curr) => acc + curr, 0) / values.length;
}

function formatMinutes(mins) {
  if (!Number.isFinite(mins) || mins <= 0) return "0 min";
  if (mins >= 60) {
    const hrs = Math.floor(mins / 60);
    const rem = Math.round(mins % 60);
    return rem === 0 ? `${hrs}h` : `${hrs}h ${rem}m`;
  }
  return `${Math.round(mins)} min`;
}

function computeRecoveryMinutes(activity) {
  if (!activity.length) return null;
  const chronological = [...activity].reverse();
  let eventStart = null;
  for (const row of chronological) {
    const distracted = Number(row.distraction_probability || 0) >= 0.65;
    if (distracted && !eventStart) { eventStart = new Date(row.timestamp).getTime(); continue; }
    if (eventStart && Number(row.distraction_probability || 0) < 0.45) {
      const mins = (new Date(row.timestamp).getTime() - eventStart) / 60000;
      if (mins > 0) return mins;
      eventStart = null;
    }
  }
  return null;
}

function computeDeepWorkStreak(activity) {
  if (!activity.length) return 0;
  const chronological = [...activity].reverse();
  let streakStart = null, maxStreak = 0;
  for (const row of chronological) {
    const focused = Number(row.distraction_probability || 0) <= 0.35;
    const ts = new Date(row.timestamp).getTime();
    if (focused && streakStart === null) streakStart = ts;
    if (!focused && streakStart !== null) { maxStreak = Math.max(maxStreak, (ts - streakStart) / 60000); streakStart = null; }
  }
  if (streakStart !== null) {
    const lastTs = new Date(chronological[chronological.length - 1].timestamp).getTime();
    maxStreak = Math.max(maxStreak, (lastTs - streakStart) / 60000);
  }
  return Math.max(0, maxStreak);
}

function renderTrendBadges(scoreValues) {
  const host = document.getElementById("trendBadges");
  if (!host) return;
  if (!scoreValues.length) { host.innerHTML = "<span class='trend-pill'>Waiting for trend data</span>"; return; }
  const recent = scoreValues.slice(-8);
  const delta = (recent[recent.length - 1] || 0) - (recent[0] || 0);
  const trendLabel = delta > 7 ? "Momentum up" : delta < -7 ? "Needs reset" : "Stable flow";
  const trendClass = delta > 7 ? "trend-pill--good" : delta < -7 ? "trend-pill--warn" : "trend-pill--neutral";
  host.innerHTML = `
    <span class="trend-pill ${trendClass}">${trendLabel}</span>
    <span class="trend-pill">Best ${Math.max(...recent).toFixed(1)}</span>
    <span class="trend-pill">Lowest ${Math.min(...recent).toFixed(1)}</span>
    <span class="trend-pill">Delta ${delta >= 0 ? "+" : ""}${delta.toFixed(1)}</span>
  `;
}

function renderAdvancedMetrics(data, scoreValues) {
  const activity = data.recent_activity || [];
  const interventions = data.interventions || [];
  const deepWorkStreak = computeDeepWorkStreak(activity);
  const recoveryMins = computeRecoveryMinutes(activity);
  const volatility = scoreValues.length > 1
    ? average(scoreValues.slice(1).map((v, i) => Math.abs(v - scoreValues[i])))
    : 0;
  let interventionEfficiency = 0;
  if (interventions.length && scoreValues.length >= 8) {
    const tail = scoreValues.slice(-8);
    const firstHalf = average(tail.slice(0, Math.max(1, Math.floor(tail.length / 2))));
    const secondHalf = average(tail.slice(Math.max(1, Math.floor(tail.length / 2))));
    interventionEfficiency = Math.max(0, Math.min(100, 50 + (secondHalf - firstHalf) * 2.2));
  }
  const el = (id) => document.getElementById(id);
  if (el("metricDeepStreak")) el("metricDeepStreak").textContent = formatMinutes(deepWorkStreak);
  if (el("metricVolatility")) el("metricVolatility").textContent = volatility.toFixed(1);
  if (el("metricRecoveryTime")) el("metricRecoveryTime").textContent = recoveryMins ? formatMinutes(recoveryMins) : "n/a";
  if (el("metricInterventionEfficiency")) el("metricInterventionEfficiency").textContent = `${interventionEfficiency.toFixed(0)}%`;
  renderTrendBadges(scoreValues);
}

// ─── Cute Alert ───────────────────────────────────────────────────────────────
function renderCuteAlert(interventions) {
  const section = document.getElementById("cuteAlert");
  const latest = interventions && interventions.length ? interventions[0] : null;
  if (!latest) { section.classList.add("hidden"); return; }
  const details = latest.details || {};
  const apps = (details.matched_apps || []).join(", ");
  const keys = (details.matched_keywords || []).join(", ");
  const reasons = (details.trigger_reasons || []).join(", ");
  const probability = Number(details.distraction_probability || 0) * 100;
  const threshold = Number(details.threshold || 0) * 100;
  section.innerHTML = `
    <div class="window-bar"><span><i class="fa-regular fa-face-smile-beam mr-1"></i> cute nudge</span></div>
    <article class="cute-nudge-card">
      <div class="cute-nudge-card__bar"></div>
      <div class="cute-nudge-card__body">
        <p class="cute-nudge-card__title">Cute Nudge</p>
        <p class="cute-nudge-card__msg">${latest.message}</p>
        <p class="cute-nudge-card__meta">App match: ${apps || "none"} | keywords: ${keys || "none"}</p>
        <p class="cute-nudge-card__meta">Reason: ${reasons || "n/a"} | risk ${probability.toFixed(1)}% (threshold ${threshold.toFixed(1)}%)</p>
        <div class="cute-nudge-card__actions">
          <span class="mini-pill">Stay in Flow</span>
          <span class="mini-pill">${details.action || "friendly_prompt"}</span>
        </div>
      </div>
    </article>
  `;
  section.classList.remove("hidden");
}

// ─── App Usage ────────────────────────────────────────────────────────────────
function renderAppUsageList(entries) {
  const host = document.getElementById("appUsageList");
  if (!host) return;
  if (!entries.length) { host.innerHTML = "<p class='text-sm'>No usage data yet.</p>"; return; }
  const maxValue = Math.max(...entries.map(e => e[1]), 1);
  host.innerHTML = entries.slice(0, 6).map(([app, count]) => {
    const width = Math.max(8, Math.round((count / maxValue) * 100));
    return `
      <div class="usage-row">
        <div class="usage-head"><span>${app}</span><span>${count}</span></div>
        <div class="usage-bar"><div class="usage-fill" style="width:${width}%"></div></div>
      </div>`;
  }).join("");
}

// ─── Main Dashboard Load ──────────────────────────────────────────────────────
async function fetchJson(url, options = {}) {
  const res = await fetch(url, options);
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
  if (res.status === 204) return null;
  return res.json();
}

async function loadDashboard() {
  spinRefreshIcon();
  try {
    const data = await fetchJson("/api/dashboard-data");
    const scores = [...data.focus_scores].reverse();
    const scoreLabels = scores.map(s => new Date(s.timestamp).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }));
    const scoreValues = scores.map(s => s.smoothed_score);
    const appUsage = data.app_usage || {};
    const appEntries = Object.entries(appUsage).sort((a, b) => b[1] - a[1]);
    const latest = scoreValues.length ? scoreValues[scoreValues.length - 1] : 0;

    drawFocusRing(latest);

    const avgDistEl = document.getElementById("avgDistraction");
    const intCountEl = document.getElementById("interventionCount");
    const statusEl = document.getElementById("focusStatus");
    if (avgDistEl) avgDistEl.textContent = `${(data.avg_distraction_probability * 100).toFixed(1)}%`;
    if (intCountEl) intCountEl.textContent = (data.interventions || []).length;
    if (statusEl) statusEl.textContent = latest < 45 ? "Distracted" : latest < 70 ? "At Risk" : "Focused";

    createFocusChart(scoreLabels, scoreValues);
    createAppChart(appEntries.map(e => e[0]), appEntries.map(e => e[1]));
    renderCuteAlert(data.interventions || []);
    renderAppUsageList(appEntries);
    renderAdvancedMetrics(data, scoreValues);
    renderSessionSummary(data);

    const latestActivity = data.recent_activity && data.recent_activity.length ? data.recent_activity[0] : null;
    renderXAICard(latestActivity);
    renderActivityCards(data.recent_activity || []);
    renderInterventionCards(data.interventions || []);

    // Study Signals (Controls tab)
    const insights = document.getElementById("keywordInsights");
    if (insights && latestActivity && latestActivity.metadata && latestActivity.metadata.classification) {
      const c = latestActivity.metadata.classification;
      insights.innerHTML = `
        <p>Screen analysis: <b>${c.is_distracted ? "Distracted content detected" : "Looks study-friendly"}</b></p>
        <p>Matched apps: ${(c.matched_apps || []).join(", ") || "none"}</p>
        <p>Matched keywords: ${(c.matched_keywords || []).join(", ") || "none"}</p>
      `;
    } else if (insights) {
      insights.innerHTML = "<p>Waiting for monitoring data...</p>";
    }

    lastRefreshTime = Date.now();
    updateRefreshIndicator();
  } catch (e) {
    const label = document.getElementById("refreshLabel");
    if (label) label.textContent = "error";
  }
}

// ─── Tabs ─────────────────────────────────────────────────────────────────────
function setActiveTab(tab) {
  document.querySelectorAll(".dash-tab").forEach(btn => {
    const isActive = (btn.dataset.tab || "") === tab;
    btn.classList.toggle("is-active", isActive);
    btn.setAttribute("aria-selected", isActive.toString());
  });
  document.querySelectorAll(".dash-page").forEach(page => {
    page.hidden = (page.dataset.page || "") !== tab;
  });
  localStorage.setItem(ACTIVE_TAB_KEY, tab);
}

function initDashboardTabs() {
  const tabs = Array.from(document.querySelectorAll(".dash-tab"));
  if (!tabs.length) return;
  tabs.forEach(btn => { btn.onclick = () => setActiveTab(btn.dataset.tab || "overview"); });
  const stored = localStorage.getItem(ACTIVE_TAB_KEY);
  const initial = stored && tabs.some(t => (t.dataset.tab || "") === stored) ? stored : "overview";
  setActiveTab(initial);
}

// ─── Pomodoro ─────────────────────────────────────────────────────────────────
function formatClock(secondsLeft) {
  const mins = Math.floor(secondsLeft / 60);
  const secs = secondsLeft % 60;
  return `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
}

function getPomodoroState() {
  const fallback = { mode: "focus", focus_minutes: 25, break_minutes: 5, phase: "focus", seconds_left: 25 * 60, running: false, cycles: 0 };
  try { return { ...fallback, ...JSON.parse(localStorage.getItem(POMODORO_STATE_KEY) || "{}") }; } catch { return fallback; }
}

function savePomodoroState(state) { localStorage.setItem(POMODORO_STATE_KEY, JSON.stringify(state)); }

function renderPomodoroState() {
  const state = getPomodoroState();
  const el = (id) => document.getElementById(id);
  if (el("pomodoroTime")) el("pomodoroTime").textContent = formatClock(Math.max(0, Number(state.seconds_left || 0)));
  if (el("pomodoroPhaseLabel")) el("pomodoroPhaseLabel").textContent = state.phase === "break" ? "Break Session" : "Focus Session";
  if (el("pomodoroMeta")) el("pomodoroMeta").textContent = `Completed cycles: ${state.cycles || 0} | ${state.running ? "Running" : "Paused"}`;
}

function applyPomodoroPreset(mode) {
  const presets = { focus: { focus: 25, breakTime: 5 }, deep: { focus: 50, breakTime: 10 }, sprint: { focus: 90, breakTime: 15 } };
  const preset = presets[mode] || presets.focus;
  savePomodoroState({ mode, focus_minutes: preset.focus, break_minutes: preset.breakTime, phase: "focus", seconds_left: preset.focus * 60, running: false, cycles: 0 });
  document.querySelectorAll(".pomodoro-preset").forEach(btn => {
    const isActive = (btn.dataset.mode || "focus") === mode;
    btn.classList.toggle("is-active", isActive);
    btn.setAttribute("aria-pressed", isActive.toString());
  });
  renderPomodoroState();
}

function runPomodoroTick() {
  const state = getPomodoroState();
  if (!state.running) return;
  state.seconds_left = Math.max(0, Number(state.seconds_left || 0) - 1);
  if (state.seconds_left === 0) {
    if (state.phase === "focus") { state.phase = "break"; state.seconds_left = Number(state.break_minutes || 5) * 60; state.cycles = Number(state.cycles || 0) + 1; }
    else { state.phase = "focus"; state.seconds_left = Number(state.focus_minutes || 25) * 60; }
  }
  savePomodoroState(state);
  renderPomodoroState();
}

function initPomodoro() {
  const el = (id) => document.getElementById(id);
  if (!el("pomodoroStartBtn") || !el("pomodoroPauseBtn") || !el("pomodoroResetBtn")) return;
  renderPomodoroState();
  el("pomodoroStartBtn").onclick = () => { const s = getPomodoroState(); s.running = true; savePomodoroState(s); renderPomodoroState(); };
  el("pomodoroPauseBtn").onclick = () => { const s = getPomodoroState(); s.running = false; savePomodoroState(s); renderPomodoroState(); };
  el("pomodoroResetBtn").onclick = () => { const s = getPomodoroState(); s.running = false; s.phase = "focus"; s.seconds_left = Number(s.focus_minutes || 25) * 60; savePomodoroState(s); renderPomodoroState(); };
  document.querySelectorAll(".pomodoro-preset").forEach(btn => { btn.onclick = () => applyPomodoroPreset(btn.dataset.mode || "focus"); });
  if (pomodoroTimer) clearInterval(pomodoroTimer);
  pomodoroTimer = setInterval(runPomodoroTick, 1000);
}

// ─── Study Todo ───────────────────────────────────────────────────────────────
function persistTodos() { localStorage.setItem(TODO_KEY, JSON.stringify(studyTodos)); }

function renderTodos() {
  const host = document.getElementById("studyTodoList");
  const summary = document.getElementById("todoSummary");
  if (!host || !summary) return;
  if (!studyTodos.length) { host.innerHTML = "<p class='text-xs opacity-80'>No tasks yet. Add your first study task.</p>"; summary.textContent = "0 done / 0 total"; return; }
  host.innerHTML = studyTodos.map((item, idx) => `
    <div class="study-task ${item.done ? "is-done" : ""}">
      <label><input type="checkbox" data-idx="${idx}" class="todo-toggle" ${item.done ? "checked" : ""} /><span>${item.text}</span></label>
      <button class="todo-remove" data-idx="${idx}" type="button" aria-label="Remove task ${item.text}"><i class="fa-solid fa-xmark" aria-hidden="true"></i></button>
    </div>
  `).join("");
  const doneCount = studyTodos.filter(i => i.done).length;
  summary.textContent = `${doneCount} done / ${studyTodos.length} total`;
  host.querySelectorAll(".todo-toggle").forEach(node => {
    node.onchange = () => { studyTodos[Number(node.dataset.idx)].done = node.checked; persistTodos(); renderTodos(); };
  });
  host.querySelectorAll(".todo-remove").forEach(node => {
    node.onclick = () => { studyTodos.splice(Number(node.dataset.idx), 1); persistTodos(); renderTodos(); };
  });
}

function initStudyTodo() {
  const input = document.getElementById("todoInput");
  const addBtn = document.getElementById("todoAddBtn");
  if (!input || !addBtn) return;
  try { studyTodos = JSON.parse(localStorage.getItem(TODO_KEY) || "[]"); if (!Array.isArray(studyTodos)) studyTodos = []; } catch { studyTodos = []; }
  const addTask = () => { const text = input.value.trim(); if (!text) return; studyTodos.push({ text, done: false }); input.value = ""; persistTodos(); renderTodos(); };
  addBtn.onclick = addTask;
  input.addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); addTask(); } });
  renderTodos();
}

// ─── Distraction Apps ─────────────────────────────────────────────────────────
async function refreshDistractionApps() {
  const apps = await fetchJson("/api/distraction-apps");
  const list = document.getElementById("distractionAppsList");
  list.innerHTML = "";
  apps.forEach(app => {
    const el = document.createElement("div");
    el.className = "app-pill";
    el.innerHTML = `<span>${app.name} <small>(${app.category})</small></span>`;
    const btn = document.createElement("button");
    btn.className = "cute-btn"; btn.type = "button";
    btn.setAttribute("aria-label", `Remove distraction app ${app.name}`);
    btn.innerHTML = `<i class="fa-solid fa-trash" aria-hidden="true"></i> Remove`;
    btn.onclick = async () => { await fetchJson(`/api/distraction-apps/${app.id}`, { method: "DELETE" }); await refreshDistractionApps(); };
    el.appendChild(btn);
    list.appendChild(el);
  });
}

function initDistractionAppForm() {
  const addBtn = document.getElementById("addDistractionApp");
  addBtn.onclick = async () => {
    const name = document.getElementById("newAppName").value.trim().toLowerCase();
    const category = document.getElementById("newAppCategory").value.trim().toLowerCase() || "general";
    if (!name) return;
    await fetchJson("/api/distraction-apps", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name, category, is_active: true }) });
    document.getElementById("newAppName").value = "";
    document.getElementById("newAppCategory").value = "";
    await refreshDistractionApps();
  };
}

// ─── Browser Block Keywords ───────────────────────────────────────────────────
function renderBlockKeywords() {
  const host = document.getElementById("blockKeywordsList");
  if (!host) return;
  if (!browserBlockKeywords.length) { host.innerHTML = "<p class='text-xs opacity-80'>No block keywords configured.</p>"; return; }
  host.innerHTML = browserBlockKeywords.map((keyword, idx) => `
    <button class="block-keyword-pill" type="button" data-idx="${idx}" aria-label="Remove block keyword ${keyword}">
      <span>${keyword}</span>
      <i class="fa-solid fa-xmark" aria-hidden="true"></i>
    </button>
  `).join("");
  host.querySelectorAll(".block-keyword-pill").forEach(btn => {
    btn.onclick = () => { browserBlockKeywords.splice(Number(btn.dataset.idx), 1); renderBlockKeywords(); };
  });
}

async function loadBrowserBlockKeywords() {
  try {
    const payload = await fetchJson("/api/browser-block-config");
    browserBlockKeywords = (payload.blocked_keywords || []).map(k => String(k).trim().toLowerCase()).filter(Boolean);
    renderBlockKeywords();
  } catch { browserBlockKeywords = []; renderBlockKeywords(); }
}

function initBrowserBlockKeywordsForm() {
  const input = document.getElementById("blockKeywordInput");
  const addBtn = document.getElementById("addBlockKeywordBtn");
  const saveBtn = document.getElementById("saveBlockKeywordsBtn");
  if (!input || !addBtn || !saveBtn) return;
  const addFromInput = () => { const value = input.value.trim().toLowerCase(); if (!value || browserBlockKeywords.includes(value)) return; browserBlockKeywords.push(value); input.value = ""; renderBlockKeywords(); };
  addBtn.onclick = addFromInput;
  input.addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); addFromInput(); } });
  saveBtn.onclick = async () => {
    saveBtn.disabled = true;
    try {
      const payload = await fetchJson("/api/browser-block-config", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ blocked_keywords: browserBlockKeywords }) });
      browserBlockKeywords = payload.blocked_keywords || browserBlockKeywords;
      renderBlockKeywords();
    } finally { saveBtn.disabled = false; }
  };
}

// ─── Theme Toggle ─────────────────────────────────────────────────────────────
function initThemeToggle() {
  const toggle = document.getElementById("themeToggle");
  const themeLabel = document.getElementById("themeLabel");
  const stored = localStorage.getItem("fg-theme");
  const applyTheme = (theme) => {
    document.body.classList.remove("theme-light", "theme-dark");
    document.body.classList.add(theme === "light" ? "theme-light" : "theme-dark");
    if (themeLabel) themeLabel.textContent = theme === "light" ? "Light" : "Dark";
    if (toggle) toggle.checked = theme === "light";
    localStorage.setItem("fg-theme", theme);
  };
  applyTheme(stored === "light" ? "light" : "dark");
  toggle.onchange = () => { applyTheme(document.body.classList.contains("theme-dark") ? "light" : "dark"); };
}

// ─── Music Player ─────────────────────────────────────────────────────────────
function updateMusicControls() {
  const icon = document.getElementById("musicPlayPauseIcon");
  if (!icon) return;
  icon.classList.toggle("control-icon--pause", musicPlaying);
  icon.classList.toggle("control-icon--play", !musicPlaying);
}

function updateMusicProgress() {
  const audio = document.getElementById("musicAudio");
  const progress = document.getElementById("musicProgress");
  if (!audio || !progress || !audio.duration || Number.isNaN(audio.duration)) { if (progress) progress.value = 0; return; }
  progress.value = Math.min(100, Math.max(0, (audio.currentTime / audio.duration) * 100)).toFixed(0);
}

function setMusicStatus(message) { const s = document.getElementById("musicStatus"); if (s) s.textContent = message; }

function selectTrack(index) {
  const audio = document.getElementById("musicAudio");
  const title = document.getElementById("musicTitle");
  const artist = document.getElementById("musicArtist");
  const cover = document.getElementById("musicCover");
  const openSpotify = document.getElementById("musicOpenSpotify");
  if (!audio || !title || !artist || !cover || !openSpotify || !musicTracks.length) return;
  musicIndex = (index + musicTracks.length) % musicTracks.length;
  const track = musicTracks[musicIndex];
  title.textContent = track.name || "Untitled";
  artist.textContent = track.artists || "Unknown artist";
  cover.src = track.image_url || "";
  openSpotify.href = track.spotify_url || "#";
  if (!track.preview_url) { audio.pause(); audio.removeAttribute("src"); musicPlaying = false; setMusicStatus("No preview for this track. Try another one."); }
  else {
    audio.src = track.preview_url; audio.currentTime = 0;
    audio.play().then(() => { musicPlaying = true; setMusicStatus("Playing 30s preview"); updateMusicControls(); })
      .catch(() => { musicPlaying = false; setMusicStatus("Preview blocked by browser autoplay. Press play."); updateMusicControls(); });
  }
  document.querySelectorAll(".music-track").forEach(el => { el.classList.toggle("is-active", Number(el.dataset.index) === musicIndex); });
  updateMusicProgress(); updateMusicControls();
}

function renderMusicTrackList() {
  const host = document.getElementById("musicTrackList");
  if (!host) return;
  if (!musicTracks.length) { host.innerHTML = "<p class='text-xs opacity-80'>No tracks found.</p>"; return; }
  host.innerHTML = musicTracks.map((track, i) => `
    <button class="music-track" type="button" data-index="${i}">
      <strong>${track.name || "Untitled"}</strong>
      <span>${track.artists || "Unknown artist"}</span>
    </button>
  `).join("");
  host.querySelectorAll(".music-track").forEach(btn => { btn.onclick = () => selectTrack(Number(btn.dataset.index)); });
}

async function loadSpotifyTracks(query = "lofi study beats") {
  try {
    setMusicStatus("Loading tracks...");
    const payload = await fetchJson(`/api/spotify/tracks?q=${encodeURIComponent(query)}&limit=12`);
    musicTracks = payload.tracks || [];
    renderMusicTrackList();
    if (!musicTracks.length) { setMusicStatus(payload.error || "No tracks found."); return; }
    if (payload.source === "itunes") setMusicStatus("Playing previews via iTunes catalog");
    selectTrack(0);
  } catch { musicTracks = []; renderMusicTrackList(); setMusicStatus("Music API unavailable right now. Try again."); }
}

function initMusicPlayer() {
  const audio = document.getElementById("musicAudio");
  const playPause = document.getElementById("musicPlayPause");
  const prev = document.getElementById("musicPrev");
  const next = document.getElementById("musicNext");
  const searchInput = document.getElementById("musicSearchInput");
  const searchBtn = document.getElementById("musicSearchBtn");
  const cover = document.getElementById("musicCover");
  const progress = document.getElementById("musicProgress");
  const autoplayInput = document.getElementById("musicAutoplay");
  if (!audio || !playPause || !prev || !next || !searchInput || !searchBtn || !cover || !progress || !autoplayInput) return;
  cover.src = "";
  musicAutoplay = localStorage.getItem("fg-music-autoplay") !== "off";
  autoplayInput.checked = musicAutoplay;
  playPause.onclick = () => {
    if (musicIndex < 0 && musicTracks.length) { selectTrack(0); return; }
    if (!audio.src) return;
    if (audio.paused) { audio.play(); musicPlaying = true; } else { audio.pause(); musicPlaying = false; }
    updateMusicControls();
  };
  prev.onclick = () => { if (!musicTracks.length) return; selectTrack(musicIndex <= 0 ? musicTracks.length - 1 : musicIndex - 1); };
  next.onclick = () => { if (!musicTracks.length) return; selectTrack((musicIndex + 1) % musicTracks.length); };
  audio.ontimeupdate = updateMusicProgress;
  progress.oninput = () => { if (!audio.duration || Number.isNaN(audio.duration)) return; audio.currentTime = (Number(progress.value) / 100) * audio.duration; };
  autoplayInput.onchange = () => { musicAutoplay = autoplayInput.checked; localStorage.setItem("fg-music-autoplay", musicAutoplay ? "on" : "off"); };
  audio.onended = () => {
    musicPlaying = false; updateMusicControls();
    if (musicAutoplay) next.click();
    else setMusicStatus("Track ended. Turn on autoplay for continuous play.");
  };
  searchBtn.onclick = () => loadSpotifyTracks(searchInput.value.trim() || "lofi study beats");
  searchInput.addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); searchBtn.click(); } });
  updateMusicControls(); updateMusicProgress();
  loadSpotifyTracks();
}

// ─── Init ─────────────────────────────────────────────────────────────────────
initThemeToggle();
initDashboardTabs();
initDistractionAppForm();
initBrowserBlockKeywordsForm();
initPomodoro();
initStudyTodo();
initMusicPlayer();
loadBrowserBlockKeywords();
refreshDistractionApps();
loadDashboard();

// Auto-refresh every 10s
setInterval(loadDashboard, 10000);
// Tick the refresh indicator every second
setInterval(updateRefreshIndicator, 1000);
