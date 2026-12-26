let fgOverlay = null;
let lastCheckAt = 0;
const CHECK_INTERVAL_MS = 7000;

function shouldSkipCurrentUrl() {
  const url = window.location.href;
  return (
    url.startsWith("http://127.0.0.1:8000") ||
    url.startsWith("http://localhost:8000") ||
    url.startsWith("https://127.0.0.1:8000") ||
    url.startsWith("https://localhost:8000")
  );
}

function getPageSignal() {
  const title = document.title || "";
  const heading = document.querySelector("h1, h2")?.textContent || "";
  const bodyText = (document.body?.innerText || "").replace(/\s+/g, " ").slice(0, 2200);
  return {
    url: window.location.href,
    title: `${title} ${heading}`.trim(),
    text: bodyText,
  };
}

function removeOverlay() {
  if (fgOverlay) {
    fgOverlay.remove();
    fgOverlay = null;
  }
}

function ensureOverlay(message, details = "") {
  if (!fgOverlay) {
    fgOverlay = document.createElement("div");
    fgOverlay.style.position = "fixed";
    fgOverlay.style.inset = "0";
    fgOverlay.style.zIndex = "2147483647";
    fgOverlay.style.background =
      "linear-gradient(145deg, rgba(255,244,250,0.98), rgba(241,255,248,0.98))";
    fgOverlay.style.display = "flex";
    fgOverlay.style.alignItems = "center";
    fgOverlay.style.justifyContent = "center";
    fgOverlay.style.fontFamily = "'Segoe UI', sans-serif";
    const iconUrl = chrome.runtime.getURL("icons/cute-favicon.svg");
    fgOverlay.innerHTML = `
      <div style="max-width:560px;border:3px solid #5f4750;border-radius:18px;background:#fff9f6;padding:22px;box-shadow:0 10px 35px rgba(0,0,0,0.15);text-align:center;">
        <img src="${iconUrl}" alt="Focus Guardian" style="width:64px;height:64px;margin:0 auto 10px;display:block;" />
        <h2 style="margin:0 0 10px;color:#5d4057;font-size:26px;">Focus Guardian ✨</h2>
        <p style="margin:0 0 10px;font-size:16px;color:#3f3f3f;">${message}</p>
        <p id="fgOverlayDetails" style="margin:0 0 14px;font-size:13px;color:#6b5c68;"></p>
        <button id="fgCloseTab" style="border:2px solid #5f4750;border-radius:10px;background:#eeb9d6;color:#3d2e38;padding:8px 14px;font-weight:700;cursor:pointer;">Close This Tab</button>
      </div>
    `;
    document.body.appendChild(fgOverlay);
    fgOverlay.querySelector("#fgCloseTab")?.addEventListener("click", () => {
      chrome.runtime.sendMessage({ type: "FG_CLOSE_TAB" });
    });
  }
  const detailsNode = fgOverlay.querySelector("#fgOverlayDetails");
  if (detailsNode) {
    detailsNode.textContent = details;
  }
}

function runCheck() {
  if (shouldSkipCurrentUrl()) {
    removeOverlay();
    return;
  }
  const now = Date.now();
  if (now - lastCheckAt < CHECK_INTERVAL_MS) return;
  lastCheckAt = now;

  const payload = getPageSignal();
  chrome.runtime.sendMessage({ type: "FG_BROWSER_CHECK", payload }, (response) => {
    if (!response || !response.ok) return;
    if (response.should_block) {
      const reasons = [
        ...(response.matched_keywords || []).map((k) => `keyword: ${k}`),
        ...(response.matched_apps || []).map((a) => `rule: ${a}`),
      ];
      ensureOverlay(
        response.message || "This page is blocked by Focus Guardian.",
        reasons.length ? `Matched ${reasons.join(" | ")}` : ""
      );
      return;
    }
    removeOverlay();
  });
}

setInterval(runCheck, CHECK_INTERVAL_MS);
window.addEventListener("yt-navigate-finish", runCheck);
window.addEventListener("popstate", runCheck);
runCheck();
