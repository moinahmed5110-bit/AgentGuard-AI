# Demo video build (Windows)

Builds a 1920x1080, sub-three-minute MP4 from the four existing screenshots plus
locally generated narration. No network calls, no credentials, no `.env` reads.
Narration claims are limited to the live verification recorded in
[TEST_REPORT.md](TEST_REPORT.md) and [AGNTID_INTEGRATION.md](AGNTID_INTEGRATION.md).

## 1. Install

From the repository root in PowerShell:

```powershell
Set-Location "C:\Projects\AgentGuard AI"
& ".\.venv\Scripts\python.exe" -m pip install imageio-ffmpeg
```

Verify the bundled ffmpeg and the SAPI voice:

```powershell
& ".\.venv\Scripts\python.exe" -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"

Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$s.GetInstalledVoices() | ForEach-Object { $_.VoiceInfo.Name }
$s.Dispose()
```

`Microsoft Zira Desktop` must appear in that list. The script uses that voice by
name and fails clearly if it is absent.

## 2. Run

Validate inputs first (no files are written in check mode):

```powershell
& ".\.venv\Scripts\python.exe" "scripts\build_demo_video.py" --check
```

Build the video:

```powershell
& ".\.venv\Scripts\python.exe" "scripts\build_demo_video.py"
```

Optional AgntID portal screenshots are inserted into the runtime and router
scenes. Pass them as repeatable flags or as trailing paths (at most two are
used):

```powershell
& ".\.venv\Scripts\python.exe" "scripts\build_demo_video.py" --portal-shot "docs\screenshots\portal-runtime.png" --portal-shot "docs\screenshots\portal-policies.png"
& ".\.venv\Scripts\python.exe" "scripts\build_demo_video.py" "docs\screenshots\portal-runtime.png" "docs\screenshots\portal-policies.png"
```

If the measured narration runs long or short, adjust the SAPI rate (range
`-10..10`, default `0`):

```powershell
& ".\.venv\Scripts\python.exe" "scripts\build_demo_video.py" --rate 1
```

## 3. Expected output

| File | Contents |
| --- | --- |
| `docs/screenshots/agentguard-demo.mp4` | 1920x1080, 30 fps, H.264 video + AAC narration, roughly 2:45-2:55; overwritten on each run |
| `docs/screenshots/agentguard-demo.timing.json` | Generation timestamp, ffmpeg path, voice, total duration, and per-scene captions, screenshot paths, narration text, start/end times |

Narration WAVs and intermediate clips are temporary build artifacts and are
removed when the build finishes. The manifest records each segment's WAV name
and duration.

Scene order and captions:

1. dashboard.png — CAPABILITY IS NOT AUTHORITY
2. portal screenshot (or dashboard.png) — LIVE AGNTID RUNTIME - REGISTERED
3. workspace-task.png — AUTHORIZED WORKFLOW - Q3 REPORT
4. protected-denied.png — GENUINE DENY - ZERO SIDE EFFECTS
5. protected-denied.png — RESTRICTED RECORD PREVENTED
6. timeline.png — EVIDENCE - TIMELINE AND RECEIPT
7. portal screenshot (or dashboard.png) — LOCAL ROUTER - KEY ISOLATION
8. timeline.png — AUTONOMOUS INTELLIGENCE. AUTHORIZED ACTIONS.

`dashboard.png` was refreshed while the runtime was connected. Two genuine
portal screenshots are included as `portal-runtime.png` and `portal-policies.png`
and are passed with `--portal-shot` during the build. Do not edit a screenshot
to imply a status it did not show.

Claims spoken in the video: a live AgntID runtime 2.0.0 was registered and used
through the official SDK; a genuine runtime denial failed at `intent_parsing`
with `policy_evaluation` skipped and zero side effects (outbox 0 before, 0
after); the restricted employee record task was prevented, reported as a
verified outcome rather than a separate denial receipt; the provider API key is held only by the local router, which generates a proxy
key for the application; the real key is not sent to AgntID or stored in receipts.
Tool selection is deterministic for repeatability while the model composes the
final response through the router, and no broader zero-data-retention guarantee
is made.

## 4. Failures

- `imageio-ffmpeg is missing` — run the install command in section 1.
- `ffmpeg is missing at ...` — reinstall `imageio-ffmpeg` into the same venv.
- `Missing required screenshot(s)` — capture the files listed below.
- `Voice 'Microsoft Zira Desktop' is not enabled` — install the English (US)
  Zira voice in Windows Settings > Time & language > Speech, then re-run.
- `Optional screenshot not found` — correct the path passed to `--portal-shot`.
- `Narration generation failed` — confirm Windows PowerShell is available and
  `System.Speech` is installed; the error text from PowerShell is printed.

## 5. Re-record screenshots

Start the app from the repository root (two terminals), if you need fresh UI
state:

```powershell
Set-Location "C:\Projects\AgentGuard AI"
& ".\.venv\Scripts\python.exe" -m uvicorn app.main:app --app-dir apps/api --port 8000
```

```powershell
Set-Location "C:\Projects\AgentGuard AI\apps\web"
npm run dev
```

Open `http://localhost:3000` in a browser, set the viewport to 1920x1080 (or use
a 1920x1080 display in full screen), then use DevTools: `Ctrl+Shift+P` →
`Capture screenshot`. Windows Snipping Tool (`Win+Shift+S`) is an alternative.
Save over the exact filenames in `docs/screenshots/`:

| File | What to show |
| --- | --- |
| `dashboard.png` | Overview with the AgntID runtime status card and registered tool list |
| `workspace-task.png` | AI Workspace after "Summarize the Q3 operations report for the weekly review." with the recorded task summary |
| `protected-denied.png` | Fail-closed protected receipt showing the denial, decision source, and zero side effects |
| `timeline.png` | Authorization Timeline for the protected task with timestamps, duration, decision source and correlation fields |
| `portal-runtime.png` (optional) | Local portal runtime 2.0.0 registration/health view |
| `portal-policies.png` (optional) | Local portal policy sync / registered tools view |

Never capture a bootstrap token, OAuth token, API key, `.env`, or any secret in
a screenshot. If you cannot reproduce a genuine live runtime decision, keep the
existing verified screenshots; do not stage or fabricate a receipt. Re-run
`--check` and then the build after replacing images.
