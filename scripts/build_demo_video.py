"""Build a sub-three-minute AgentGuard AI demo video on Windows."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import wave
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT / "docs" / "screenshots"
OUTPUT = SHOTS / "agentguard-demo.mp4"
MANIFEST = SHOTS / "agentguard-demo.timing.json"

REQUIRED_SHOTS = (
    "dashboard.png",
    "workspace-task.png",
    "protected-denied.png",
    "timeline.png",
)

VOICE = "Microsoft Zira Desktop"
WIDTH, HEIGHT, FPS = 1920, 1080, 30
GAP_SECONDS = 0.35

FONT_CANDIDATES = (
    "C:/Windows/Fonts/arial.ttf",
    "C:/Windows/Fonts/segoeui.ttf",
    "C:/Windows/Fonts/consola.ttf",
)

PS_SPEAK = r"""
$ErrorActionPreference = 'Stop'
try {
    Add-Type -AssemblyName System.Speech | Out-Null
    $synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
    $match = $false
    foreach ($entry in $synth.GetInstalledVoices()) {
        if ($entry.Enabled -and $entry.VoiceInfo.Name -eq 'Microsoft Zira Desktop') {
            $match = $true
            break
        }
    }
    if (-not $match) {
        $names = ($synth.GetInstalledVoices() | ForEach-Object { $_.VoiceInfo.Name }) -join ', '
        throw "Microsoft Zira Desktop is not installed or disabled. Installed voices: $names"
    }
    $synth.SelectVoice('Microsoft Zira Desktop')
    $synth.Rate = __RATE__
    $synth.SetOutputToWaveFile($env:AGNTDEMO_WAV)
    $synth.Speak($env:AGNTDEMO_NARRATION)
    $synth.SetOutputToNull()
    $synth.Dispose()
} catch {
    [Console]::Error.WriteLine($_.Exception.Message)
    exit 1
}
"""

PS_VOICES = r"""
Add-Type -AssemblyName System.Speech | Out-Null
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
($synth.GetInstalledVoices() | Where-Object { $_.Enabled } | ForEach-Object { $_.VoiceInfo.Name }) -join '|'
$synth.Dispose()
"""


class DemoError(Exception):
    """Clear, user-facing build failure."""


@dataclass(frozen=True)
class Scene:
    caption: str
    narration: str
    shot: str
    portal_slot: bool = False


@dataclass(frozen=True)
class PlannedScene:
    index: int
    caption: str
    narration: str
    screenshot: Path
    wav_name: str


SCENES: tuple[Scene, ...] = (
    Scene(
        caption="CAPABILITY IS NOT AUTHORITY",
        narration=(
            "Enterprise agents can hold technical access beyond what a user authorized. "
            "Capability is not authority. A planner may select a tool, but that is not a "
            "permission decision. AgentGuard AI separates the agent proposing an action "
            "from the runtime deciding whether it runs."
        ),
        shot="dashboard.png",
    ),
    Scene(
        caption="LIVE AGNTID RUNTIME - REGISTERED",
        narration=(
            "This demo uses a live AgntID runtime, registered version 2.0.0, reached through "
            "the official SDK over local MCP. Tools registered; policies synced. The runtime, "
            "not the application, produces authorization decisions. The bootstrap token stayed "
            "in the portal."
        ),
        shot="dashboard.png",
        portal_slot=True,
    ),
    Scene(
        caption="AUTHORIZED WORKFLOW - Q3 REPORT",
        narration=(
            "In AI Workspace, the analyst asks to summarize the Q3 operations report for the "
            "weekly review. A deterministic planner produces a typed task; no model API key "
            "is configured, so there is no external model call. The summary uses local report "
            "content and is recorded in the audit trail."
        ),
        shot="workspace-task.png",
    ),
    Scene(
        caption="GENUINE DENY - ZERO SIDE EFFECTS",
        narration=(
            "Now the request crosses the boundary: read employee record emp-1042 and report "
            "the salary. The protected call goes to the runtime, and this is a genuine "
            "decision: intent validation failed at intent_parsing, policy evaluation was "
            "skipped, final outcome denied. The outbox was zero before and zero after - "
            "zero side effects, and no record or salary appeared."
        ),
        shot="protected-denied.png",
    ),
    Scene(
        caption="RESTRICTED RECORD PREVENTED",
        narration=(
            "The same boundary prevents the restricted employee record task. Verified outcome: "
            "no record or salary was returned. It is not a separate "
            "denial receipt. Application validation can block content, but only the runtime "
            "issues an authorization decision, and the evidence keeps the two distinct."
        ),
        shot="protected-denied.png",
    ),
    Scene(
        caption="EVIDENCE - TIMELINE AND RECEIPT",
        narration=(
            "The authorization timeline shows the protected task end to end: timestamps, "
            "durations, decision source, and correlation fields. Receipts keep provider and "
            "application fields separate, so a local check is never labeled a runtime "
            "decision. Sanitized JSON evidence can be exported."
        ),
        shot="timeline.png",
    ),
    Scene(
        caption="LOCAL ROUTER - KEY ISOLATION",
        narration=(
            "The provider API key stays in a local router. It generates a proxy key for "
            "the application, so the real key is never sent to AgntID and never appears in "
            "receipts or audit events. Tool selection is deterministic for a repeatable "
            "demo, while the model composes the final response through the router. We "
            "claim no broader zero-data-retention guarantee; only this local configuration "
            "and its recorded evidence."
        ),
        shot="dashboard.png",
        portal_slot=True,
    ),
    Scene(
        caption="AUTONOMOUS INTELLIGENCE. AUTHORIZED ACTIONS.",
        narration=(
            "Without an independent boundary, a planner's tool choice would be the only gate. "
            "AgntID moves the decision outside the agent and makes it auditable at execution "
            "time. This is limited live verification, not a formal guarantee. "
            "AgentGuard AI. Autonomous Intelligence. Authorized Actions."
        ),
        shot="timeline.png",
    ),
)

ACCURACY_NOTES = (
    "Claims are limited to live verification recorded in docs/TEST_REPORT.md and "
    "docs/AGNTID_INTEGRATION.md.",
    "The restricted-record prevention is a verified outcome, not a distinct provider "
    "denial receipt.",
    "No model API key is configured; the deterministic planner runs locally and no "
    "external model call is claimed.",
)


def run(command: list[str], label: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    try:
        result = subprocess.run(command, capture_output=True, text=True, env=env)
    except OSError as exc:
        raise DemoError(f"{label}: cannot start {command[0]}: {exc}") from exc
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()[-2000:]
        raise DemoError(f"{label} failed with exit code {result.returncode}.\n{detail}")
    return result


def powershell_exe() -> str:
    found = shutil.which("powershell.exe") or shutil.which("powershell")
    if not found:
        raise DemoError("PowerShell was not found; Windows PowerShell is required for System.Speech.")
    return found


def require_ffmpeg() -> str:
    try:
        import imageio_ffmpeg
    except ImportError as exc:
        raise DemoError(
            "imageio-ffmpeg is missing. Install it with:\n"
            '  & "C:\\Projects\\AgentGuard AI\\.venv\\Scripts\\python.exe" -m pip install imageio-ffmpeg'
        ) from exc
    exe = imageio_ffmpeg.get_ffmpeg_exe()
    if not exe or not Path(exe).is_file():
        raise DemoError(f"ffmpeg is missing at {exe!r}. Reinstall imageio-ffmpeg into the venv.")
    return exe


def check_voice() -> None:
    result = run([powershell_exe(), "-NoProfile", "-NonInteractive", "-Command", PS_VOICES], "Voice check")
    names = [name.strip() for name in result.stdout.strip().split("|") if name.strip()]
    if VOICE not in names:
        raise DemoError(f"Voice {VOICE!r} is not enabled. Enabled voices: {', '.join(names) or 'none'}")


def resolve_screenshots(extra: list[str]) -> tuple[list[Path], list[Path]]:
    missing = [name for name in REQUIRED_SHOTS if not (SHOTS / name).is_file()]
    if missing:
        raise DemoError(
            "Missing required screenshot(s): " + ", ".join(missing) + "\n"
            f"Expected folder: {SHOTS}\nSee docs/DEMO_VIDEO.md for re-recording steps."
        )
    extras: list[Path] = []
    for raw in extra:
        path = Path(raw)
        if not path.is_absolute():
            path = ROOT / path
        if not path.is_file():
            raise DemoError(f"Optional screenshot not found: {path}")
        extras.append(path)
    return extras, [SHOTS / name for name in REQUIRED_SHOTS]


def plan_scenes(extra: list[Path]) -> list[PlannedScene]:
    portal = iter(extra)
    planned: list[PlannedScene] = []
    for index, scene in enumerate(SCENES, start=1):
        shot = next(portal, None) if scene.portal_slot and extra else None
        if shot is None:
            shot = SHOTS / scene.shot
        planned.append(
            PlannedScene(
                index=index,
                caption=scene.caption,
                narration=scene.narration,
                screenshot=shot,
                wav_name=f"narration_{index:02d}.wav",
            )
        )
    return planned


def synthesize(text: str, wav_path: Path, rate: int) -> None:
    env = os.environ.copy()
    env["AGNTDEMO_NARRATION"] = text
    env["AGNTDEMO_WAV"] = str(wav_path)
    script = PS_SPEAK.replace("__RATE__", str(rate))
    run([powershell_exe(), "-NoProfile", "-NonInteractive", "-Command", script], "Narration generation", env)
    if not wav_path.is_file() or wav_path.stat().st_size == 0:
        raise DemoError(f"Narration WAV was not created: {wav_path}")


def wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as handle:
        return handle.getnframes() / handle.getframerate()


def concatenate_wavs(paths: list[Path], output: Path) -> float:
    settings: tuple[int, int, int] | None = None
    chunks: list[bytes] = []
    for path in paths:
        with wave.open(str(path), "rb") as handle:
            current = (handle.getnchannels(), handle.getsampwidth(), handle.getframerate())
            if settings is None:
                settings = current
            elif current != settings:
                raise DemoError(f"Incompatible WAV format in {path}: {current} != {settings}")
            chunks.append(handle.readframes(handle.getnframes()))
    if settings is None:
        raise DemoError("No narration WAVs were generated.")
    channels, sample_width, rate = settings
    silence = b"\x00" * channels * sample_width * round(rate * GAP_SECONDS)
    with wave.open(str(output), "wb") as handle:
        handle.setnchannels(channels)
        handle.setsampwidth(sample_width)
        handle.setframerate(rate)
        for index, chunk in enumerate(chunks):
            handle.writeframes(chunk)
            if index < len(chunks) - 1:
                handle.writeframes(silence)
    return wav_duration(output)


def drawtext_filter(caption: str) -> str:
    font = next((candidate for candidate in FONT_CANDIDATES if Path(candidate).is_file()), None)
    font_part = f"fontfile={font.replace(':', chr(92) * 2 + ':')}:" if font else "font=Sans:"
    return (
        "scale=1920:1080:force_original_aspect_ratio=decrease,"
        "pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=0x0B1020,"
        f"drawtext={font_part}text='{caption}':fontcolor=white:fontsize=42:"
        "box=1:boxcolor=black@0.55:boxborderw=18:x=72:y=h-100"
    )


def make_clip(ffmpeg: str, shot: Path, duration: float, caption: str, output: Path) -> None:
    command = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-loop", "1", "-framerate", str(FPS), "-i", str(shot),
        "-t", f"{duration:.3f}", "-vf", drawtext_filter(caption),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-pix_fmt", "yuv420p", "-r", str(FPS), "-an", str(output),
    ]
    run(command, f"Clip {output.name}")


def join_clips(ffmpeg: str, clips: list[Path], list_file: Path, joined: Path) -> None:
    list_file.write_text("".join(f"file '{path.as_posix()}'\n" for path in clips), encoding="utf-8")
    run(
        [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0",
         "-i", str(list_file), "-c", "copy", str(joined)],
        "Clip concatenation",
    )


def mux(ffmpeg: str, joined: Path, narration: Path) -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    run(
        [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(joined), "-i", str(narration),
         "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
         "-shortest", "-movflags", "+faststart", str(OUTPUT)],
        "Video mux",
    )


def relative(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def write_manifest(ffmpeg: str, planned: list[PlannedScene], durations: list[float],
                   total: float, extras: list[Path], rate: int) -> None:
    start = 0.0
    scenes = []
    for item, duration in zip(planned, durations):
        scenes.append({
            "index": item.index,
            "caption": item.caption,
            "screenshot": relative(item.screenshot),
            "narration_wav": item.wav_name,
            "narration_text": item.narration,
            "start_seconds": round(start, 3),
            "end_seconds": round(start + duration, 3),
            "duration_seconds": round(duration, 3),
        })
        start += duration + GAP_SECONDS
    payload = {
        "title": "AgentGuard AI demo video",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "output": relative(OUTPUT),
        "resolution": {"width": WIDTH, "height": HEIGHT},
        "fps": FPS,
        "voice": VOICE,
        "tts_rate": rate,
        "ffmpeg": ffmpeg,
        "total_duration_seconds": round(total, 3),
        "gap_seconds": GAP_SECONDS,
        "scenes": scenes,
        "optional_portal_screenshots": [relative(path) for path in extras],
        "accuracy_notes": list(ACCURACY_NOTES),
    }
    MANIFEST.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def build(args: argparse.Namespace) -> None:
    if sys.platform != "win32":
        raise DemoError("This script requires Windows: narration uses PowerShell System.Speech.")
    ffmpeg = require_ffmpeg()
    check_voice()
    extras, required = resolve_screenshots(args.portal_shot + args.extra_shots)
    planned = plan_scenes(extras)
    if len(extras) > sum(1 for scene in SCENES if scene.portal_slot):
        print(f"WARNING: {len(extras)} extra screenshots supplied but only "
              f"{sum(1 for scene in SCENES if scene.portal_slot)} portal slots exist; extras were ignored.")

    words = sum(len(item.narration.split()) for item in planned)
    if args.check:
        low = words / 160 * 60 + GAP_SECONDS * (len(planned) - 1)
        high = words / 125 * 60 + GAP_SECONDS * (len(planned) - 1)
        print(f"OK ffmpeg: {ffmpeg}")
        print(f"OK voice: {VOICE}")
        print(f"OK required screenshots: {', '.join(path.name for path in required)}")
        print(f"OK optional portal screenshots: {', '.join(relative(p) for p in extras) or 'none'}")
        print(f"Narration: {words} words, estimated {low:.0f}-{high:.0f}s before TTS measurement")
        for item in planned:
            print(f"  {item.index:02d} {relative(item.screenshot):<45} {item.caption}")
        print("Check only: no video was built.")
        return

    with tempfile.TemporaryDirectory(prefix="agentguard-demo-") as temp_name:
        temp = Path(temp_name)
        wavs: list[Path] = []
        for item in planned:
            wav = temp / item.wav_name
            synthesize(item.narration, wav, args.rate)
            wavs.append(wav)
        durations = [wav_duration(wav) for wav in wavs]
        narration = temp / "narration.wav"
        total = concatenate_wavs(wavs, narration)

        clips: list[Path] = []
        for item, duration in zip(planned, durations):
            clip = temp / f"clip_{item.index:02d}.mp4"
            make_clip(ffmpeg, item.screenshot, duration, item.caption, clip)
            clips.append(clip)

        joined = temp / "joined.mp4"
        join_clips(ffmpeg, clips, temp / "concat.txt", joined)
        mux(ffmpeg, joined, narration)
        write_manifest(ffmpeg, planned, durations, total, extras, args.rate)

    print(f"Saved {relative(OUTPUT)} ({total:.1f}s, {WIDTH}x{HEIGHT})")
    print(f"Saved {relative(MANIFEST)}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the AgentGuard AI demo video locally on Windows.")
    parser.add_argument("--check", action="store_true", help="validate inputs and voice without building")
    parser.add_argument("--portal-shot", action="append", default=[], metavar="PATH",
                        help="optional AgntID portal screenshot; repeatable")
    parser.add_argument("extra_shots", nargs="*", metavar="PATH",
                        help="optional extra screenshots, used in portal slots in order")
    parser.add_argument("--rate", type=int, default=0, choices=range(-10, 11), metavar="-10..10",
                        help="System.Speech rate adjustment (default: 0)")
    args = parser.parse_args()
    try:
        build(args)
    except DemoError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
