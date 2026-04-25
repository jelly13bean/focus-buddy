const DEFAULT_API_BASE = "http://127.0.0.1:8000/api";

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  if (message?.type === "FG_CLOSE_TAB") {
    chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
      const tabId = tabs?.[0]?.id;
      if (typeof tabId === "number") {
        chrome.tabs.remove(tabId);
      }
    });
    sendResponse({ ok: true });
    return false;
  }

  if (!message || message.type !== "FG_BROWSER_CHECK") {
    return false;
  }

  (async () => {
    try {
      const { apiBase } = await chrome.storage.sync.get({
        apiBase: DEFAULT_API_BASE,
      });
      const resp = await fetch(`${apiBase.replace(/\/$/, "")}/browser-check`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          url: message.payload?.url || "",
          title: message.payload?.title || "",
          text: message.payload?.text || "",
        }),
      });
      if (!resp.ok) {
        sendResponse({ ok: false, shouldBlock: false, error: `HTTP ${resp.status}` });
        return;
      }
      const data = await resp.json();
      sendResponse({ ok: true, ...data });
    } catch (error) {
      sendResponse({ ok: false, shouldBlock: false, error: String(error) });
    }
  })();

  return true;
});
