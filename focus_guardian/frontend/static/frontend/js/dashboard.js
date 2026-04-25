let focusChart;
let appChart;
let musicTracks = [];
let musicIndex = -1;
let musicPlaying = false;
let musicAutoplay = true;
let browserBlockKeywords = [];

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
      plugins: {
        legend: { display: false },
      },
      scales: {
        y: {
          min: 0,
          max: 100,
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
        borderWidth: 2,
        borderColor: "#ffffff",
        hoverOffset: 4,
      }],
    },
    options: {
      cutout: "62%",
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: "#ffffff",
          titleColor: "#3f3352",
          bodyColor: "#3f3352",
          borderColor: "#b9a7ce",
          borderWidth: 1,
        },
      },
    },
  });
}

function buildTable(columns, rows) {
  const head = `<tr>${columns.map((c) => `<th>${c}</th>`).join("")}</tr>`;
  const body = rows.map((r) => `<tr>${r.map((v) => `<td>${v}</td>`).join("")}</tr>`).join("");
  return `<table>${head}${body}</table>`;
}

async function fetchJson(url, options = {}) {
  const res = await fetch(url, options);
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
  if (res.status === 204) return null;
  return res.json();
}

async function refreshDistractionApps() {
  const apps = await fetchJson("/api/distraction-apps");
  const list = document.getElementById("distractionAppsList");
  list.innerHTML = "";
  apps.forEach((app) => {
    const el = document.createElement("div");
    el.className = "app-pill";
    el.innerHTML = `<span>${app.name} <small>(${app.category})</small></span>`;
    const btn = document.createElement("button");
    btn.className = "cute-btn";
    btn.textContent = "Remove";
    btn.onclick = async () => {
      await fetchJson(`/api/distraction-apps/${app.id}`, { method: "DELETE" });
      await refreshDistractionApps();
    };
    el.appendChild(btn);
    list.appendChild(el);
  });
}

function renderCuteAlert(interventions) {
  const section = document.getElementById("cuteAlert");
  const latest = interventions && interventions.length ? interventions[0] : null;
  if (!latest) {
    section.classList.add("hidden");
    return;
  }

  const details = latest.details || {};
  const apps = (details.matched_apps || []).join(", ");
  const keys = (details.matched_keywords || []).join(", ");
  section.innerHTML = `
    <div class="window-bar"><span><i class="fa-regular fa-face-smile-beam mr-1"></i> cute nudge</span></div>
    <article class="cute-nudge-card">
      <div class="cute-nudge-card__bar"></div>
      <div class="cute-nudge-card__body">
        <p class="cute-nudge-card__title">Cute Nudge</p>
        <p class="cute-nudge-card__msg">${latest.message}</p>
        <p class="cute-nudge-card__meta">App match: ${apps || "none"} | keywords: ${keys || "none"}</p>
        <div class="cute-nudge-card__actions">
          <span class="mini-pill">Stay in Flow</span>
          <span class="mini-pill">${details.action || "friendly_prompt"}</span>
        </div>
      </div>
    </article>
  `;
  section.classList.remove("hidden");
}

async function loadDashboard() {
  const data = await fetchJson("/api/dashboard-data");
  const scores = [...data.focus_scores].reverse();
  const scoreLabels = scores.map((s) => new Date(s.timestamp).toLocaleTimeString());
  const scoreValues = scores.map((s) => s.smoothed_score);
  const appUsage = data.app_usage || {};
  const appEntries = Object.entries(appUsage).sort((a, b) => b[1] - a[1]);

  const latest = scoreValues.length ? scoreValues[scoreValues.length - 1] : 0;
  document.getElementById("currentScore").innerText = latest.toFixed(1);
  document.getElementById("avgDistraction").innerText = `${(data.avg_distraction_probability * 100).toFixed(1)}%`;
  document.getElementById("interventionCount").innerText = (data.interventions || []).length;
  document.getElementById("focusStatus").innerText = latest < 55 ? "Need a focus reset 💫" : "Locked in and studying 🌸";

  createFocusChart(scoreLabels, scoreValues);
  createAppChart(appEntries.map((e) => e[0]), appEntries.map((e) => e[1]));
  renderCuteAlert(data.interventions || []);
  renderAppUsageList(appEntries);

  const activityRows = (data.recent_activity || []).slice(0, 20).map((a) => [
    new Date(a.timestamp).toLocaleTimeString(),
    a.active_app,
    a.idle_time_seconds.toFixed(1),
    `${(a.distraction_probability * 100).toFixed(1)}%`,
  ]);
  document.getElementById("activityTable").innerHTML = buildTable(["Time", "App", "Idle(s)", "Distracted"], activityRows);

  const intRows = (data.interventions || []).slice(0, 20).map((i) => [
    new Date(i.timestamp).toLocaleTimeString(),
    i.intervention_type,
    i.message,
  ]);
  document.getElementById("interventionTable").innerHTML = buildTable(["Time", "Type", "Message"], intRows);

  const latestActivity = data.recent_activity && data.recent_activity.length ? data.recent_activity[0] : null;
  const insights = document.getElementById("keywordInsights");
  if (latestActivity && latestActivity.metadata && latestActivity.metadata.classification) {
    const c = latestActivity.metadata.classification;
    insights.innerHTML = `
      <p>Screen analysis: <b>${c.is_distracted ? "Distracted content detected" : "Looks study-friendly"}</b></p>
      <p>Matched apps: ${(c.matched_apps || []).join(", ") || "none"}</p>
      <p>Matched keywords: ${(c.matched_keywords || []).join(", ") || "none"}</p>
    `;
  } else {
    insights.innerHTML = "<p>Waiting for monitoring data...</p>";
  }
}

function renderAppUsageList(entries) {
  const host = document.getElementById("appUsageList");
  if (!host) return;
  if (!entries.length) {
    host.innerHTML = "<p class='text-sm'>No usage data yet.</p>";
    return;
  }
  const maxValue = Math.max(...entries.map((e) => e[1]), 1);
  host.innerHTML = entries.slice(0, 6).map(([app, count]) => {
    const width = Math.max(8, Math.round((count / maxValue) * 100));
    return `
      <div class="usage-row">
        <div class="usage-head">
          <span>${app}</span>
          <span>${count}</span>
        </div>
        <div class="usage-bar">
          <div class="usage-fill" style="width:${width}%"></div>
        </div>
      </div>
    `;
  }).join("");
}

function renderBlockKeywords() {
  const host = document.getElementById("blockKeywordsList");
  if (!host) return;
  if (!browserBlockKeywords.length) {
    host.innerHTML = "<p class='text-xs opacity-80'>No block keywords configured.</p>";
    return;
  }
  host.innerHTML = browserBlockKeywords.map((keyword, idx) => `
    <button class="block-keyword-pill" type="button" data-idx="${idx}">
      <span>${keyword}</span>
      <i class="fa-solid fa-xmark"></i>
    </button>
  `).join("");
  host.querySelectorAll(".block-keyword-pill").forEach((btn) => {
    btn.onclick = () => {
      const idx = Number(btn.dataset.idx);
      browserBlockKeywords.splice(idx, 1);
      renderBlockKeywords();
    };
  });
}

async function loadBrowserBlockKeywords() {
  try {
    const payload = await fetchJson("/api/browser-block-config");
    browserBlockKeywords = (payload.blocked_keywords || []).map((k) => String(k).trim().toLowerCase()).filter(Boolean);
    renderBlockKeywords();
  } catch (_error) {
    browserBlockKeywords = [];
    renderBlockKeywords();
  }
}

function initBrowserBlockKeywordsForm() {
  const input = document.getElementById("blockKeywordInput");
  const addBtn = document.getElementById("addBlockKeywordBtn");
  const saveBtn = document.getElementById("saveBlockKeywordsBtn");
  if (!input || !addBtn || !saveBtn) return;

  const addFromInput = () => {
    const value = input.value.trim().toLowerCase();
    if (!value || browserBlockKeywords.includes(value)) return;
    browserBlockKeywords.push(value);
    input.value = "";
    renderBlockKeywords();
  };

  addBtn.onclick = addFromInput;
  input.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      event.preventDefault();
      addFromInput();
    }
  });
  saveBtn.onclick = async () => {
    saveBtn.disabled = true;
    try {
      const payload = await fetchJson("/api/browser-block-config", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ blocked_keywords: browserBlockKeywords }),
      });
      browserBlockKeywords = payload.blocked_keywords || browserBlockKeywords;
      renderBlockKeywords();
    } finally {
      saveBtn.disabled = false;
    }
  };
}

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

  toggle.onchange = () => {
    const nextTheme = document.body.classList.contains("theme-dark") ? "light" : "dark";
    applyTheme(nextTheme);
  };
}

function initDistractionAppForm() {
  const addBtn = document.getElementById("addDistractionApp");
  addBtn.onclick = async () => {
    const name = document.getElementById("newAppName").value.trim().toLowerCase();
    const category = document.getElementById("newAppCategory").value.trim().toLowerCase() || "general";
    if (!name) return;
    await fetchJson("/api/distraction-apps", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, category, is_active: true }),
    });
    document.getElementById("newAppName").value = "";
    document.getElementById("newAppCategory").value = "";
    await refreshDistractionApps();
  };
}

function updateMusicControls() {
  const icon = document.getElementById("musicPlayPauseIcon");
  if (!icon) return;
  icon.classList.toggle("control-icon--pause", musicPlaying);
  icon.classList.toggle("control-icon--play", !musicPlaying);
}

function updateMusicProgress() {
  const audio = document.getElementById("musicAudio");
  const progress = document.getElementById("musicProgress");
  if (!audio || !progress) return;
  if (!audio.duration || Number.isNaN(audio.duration)) {
    progress.value = 0;
    return;
  }
  const pct = Math.min(100, Math.max(0, (audio.currentTime / audio.duration) * 100));
  progress.value = pct.toFixed(0);
}

function setMusicStatus(message) {
  const status = document.getElementById("musicStatus");
  if (status) status.textContent = message;
}

function selectTrack(index) {
  const audio = document.getElementById("musicAudio");
  const title = document.getElementById("musicTitle");
  const artist = document.getElementById("musicArtist");
  const cover = document.getElementById("musicCover");
  const openSpotify = document.getElementById("musicOpenSpotify");
  if (!audio || !title || !artist || !cover || !openSpotify) return;
  if (!musicTracks.length) return;

  musicIndex = (index + musicTracks.length) % musicTracks.length;
  const track = musicTracks[musicIndex];
  title.textContent = track.name || "Untitled";
  artist.textContent = track.artists || "Unknown artist";
  cover.src = track.image_url || "";
  openSpotify.href = track.spotify_url || "#";

  if (!track.preview_url) {
    audio.pause();
    audio.removeAttribute("src");
    musicPlaying = false;
    setMusicStatus("No preview for this track. Try another one.");
  } else {
    audio.src = track.preview_url;
    audio.currentTime = 0;
    audio.play().then(() => {
      musicPlaying = true;
      setMusicStatus("Playing 30s preview");
      updateMusicControls();
    }).catch(() => {
      musicPlaying = false;
      setMusicStatus("Preview blocked by browser autoplay. Press play.");
      updateMusicControls();
    });
  }

  document.querySelectorAll(".music-track").forEach((el) => {
    el.classList.toggle("is-active", Number(el.dataset.index) === musicIndex);
  });
  updateMusicProgress();
  updateMusicControls();
}

function renderMusicTrackList() {
  const host = document.getElementById("musicTrackList");
  if (!host) return;
  if (!musicTracks.length) {
    host.innerHTML = "<p class='text-xs opacity-80'>No tracks found.</p>";
    return;
  }
  host.innerHTML = musicTracks.map((track, i) => `
    <button class="music-track" type="button" data-index="${i}">
      <strong>${track.name || "Untitled"}</strong>
      <span>${track.artists || "Unknown artist"}</span>
    </button>
  `).join("");
  host.querySelectorAll(".music-track").forEach((btn) => {
    btn.onclick = () => selectTrack(Number(btn.dataset.index));
  });
}

async function loadSpotifyTracks(query = "lofi study beats") {
  try {
    setMusicStatus("Loading tracks...");
    const q = encodeURIComponent(query);
    const payload = await fetchJson(`/api/spotify/tracks?q=${q}&limit=12`);
    musicTracks = payload.tracks || [];
    renderMusicTrackList();
    if (!musicTracks.length) {
      setMusicStatus(payload.error || "No tracks found.");
      return;
    }
    if (payload.source === "itunes") {
      setMusicStatus("Playing previews via iTunes catalog");
    }
    selectTrack(0);
  } catch (error) {
    musicTracks = [];
    renderMusicTrackList();
    setMusicStatus("Music API unavailable right now. Try again.");
  }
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
  const storedAutoplay = localStorage.getItem("fg-music-autoplay");
  musicAutoplay = storedAutoplay !== "off";
  autoplayInput.checked = musicAutoplay;

  playPause.onclick = () => {
    if (musicIndex < 0 && musicTracks.length) {
      selectTrack(0);
      return;
    }
    if (!audio.src) return;
    if (audio.paused) {
      audio.play();
      musicPlaying = true;
    } else {
      audio.pause();
      musicPlaying = false;
    }
    updateMusicControls();
  };
  prev.onclick = () => {
    if (!musicTracks.length) return;
    selectTrack(musicIndex <= 0 ? musicTracks.length - 1 : musicIndex - 1);
  };
  next.onclick = () => {
    if (!musicTracks.length) return;
    selectTrack((musicIndex + 1) % musicTracks.length);
  };
  audio.ontimeupdate = updateMusicProgress;
  progress.oninput = () => {
    if (!audio.duration || Number.isNaN(audio.duration)) return;
    audio.currentTime = (Number(progress.value) / 100) * audio.duration;
  };
  autoplayInput.onchange = () => {
    musicAutoplay = autoplayInput.checked;
    localStorage.setItem("fg-music-autoplay", musicAutoplay ? "on" : "off");
  };
  audio.onended = () => {
    musicPlaying = false;
    updateMusicControls();
    if (musicAutoplay) {
      next.click();
    } else {
      setMusicStatus("Track ended. Turn on autoplay for continuous play.");
    }
  };
  searchBtn.onclick = () => loadSpotifyTracks(searchInput.value.trim() || "lofi study beats");
  searchInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      event.preventDefault();
      searchBtn.click();
    }
  });

  updateMusicControls();
  updateMusicProgress();
  loadSpotifyTracks();
}

initThemeToggle();
initDistractionAppForm();
initBrowserBlockKeywordsForm();
initMusicPlayer();
loadBrowserBlockKeywords();
refreshDistractionApps();
loadDashboard();
setInterval(loadDashboard, 5000);
