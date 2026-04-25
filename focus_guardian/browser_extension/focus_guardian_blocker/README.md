# Focus Guardian App Blocker (Chrome Extension)

This extension checks current website title/text against the local Focus Guardian backend and blocks distracting content with an overlay.

## 1) Start backend

Run Django backend on:

- `http://127.0.0.1:8000`

The extension calls:

- `POST /api/browser-check`

## 2) Load extension in Chrome

1. Open `chrome://extensions`
2. Enable **Developer mode**
3. Click **Load unpacked**
4. Select this folder:
   - `browser_extension/focus_guardian_blocker`

## 3) Configure block keywords

Use the Focus Guardian dashboard:

- Open **AI keyword watch** panel
- Add/remove values in **Browser block keywords**
- Click **Save keywords**

Extension reads these from backend API automatically.

## 4) How it blocks

- On normal web pages, script checks every few seconds.
- If backend returns `should_block=true`, overlay appears with reason.
- User can click **Close This Tab**.

## Notes

- Rules combine:
  - configured distraction apps from dashboard
  - blocked keywords list
- Extension skips your local dashboard/backend URLs (`localhost:8000` / `127.0.0.1:8000`) to avoid self-blocking.
