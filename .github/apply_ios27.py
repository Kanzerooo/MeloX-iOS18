import base64
import io
import lzma
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
parts = sorted(ROOT.glob("ios27_payload_*.b64"), key=lambda p: int(p.stem.rsplit("_", 1)[1]))
if not parts:
    raise SystemExit("missing ios27 payload chunks")
payload = "".join(part.read_text(encoding="utf-8") for part in parts)
data = base64.b64decode("".join(payload.split()))
with tarfile.open(fileobj=io.BytesIO(data), mode="r:xz") as archive:
    for member in archive.getmembers():
        if not member.isfile():
            continue
        name = member.name.lstrip("./")
        if not name.startswith("MeloX/") or ".." in Path(name).parts:
            raise SystemExit(f"unexpected payload member: {name}")
        target = ROOT.parent / name
        target.parent.mkdir(parents=True, exist_ok=True)
        extracted = archive.extractfile(member)
        if extracted is None:
            raise SystemExit(f"missing payload body: {name}")
        target.write_bytes(extracted.read())
        print(f"wrote {name} ({target.stat().st_size} bytes)")

override = ROOT / "ios27_ContentView.b64"
if override.exists():
    raw = base64.b64decode("".join(override.read_text(encoding="utf-8").split()))
    content = lzma.decompress(raw)
    target = ROOT.parent / "MeloX/App/ContentView.swift"
    target.write_bytes(content)
    print(f"patched {target.name} ({len(content)} bytes)")

# Build 18 overlay: native SwiftUI spring motion, fixed root mini dock,
# full-window player overlay, lightweight morph preview, layered shadows,
# and dark status bar/home indicator chrome.
OVERLAY_URL = "https://aka.doubaocdn.com/s/KfwFs251C5"
request = urllib.request.Request(
    OVERLAY_URL,
    headers={"User-Agent": "MeloX-build"},
)
with urllib.request.urlopen(request, timeout=180) as response:
    overlay = response.read()
if len(overlay) < 10000:
    raise SystemExit(f"overlay download too small: {len(overlay)}")
with tarfile.open(fileobj=io.BytesIO(overlay), mode="r:xz") as archive:
    for member in archive.getmembers():
        if not member.isfile():
            continue
        name = member.name.lstrip("./")
        if not name.startswith("MeloX/") or ".." in Path(name).parts:
            raise SystemExit(f"unexpected overlay member: {name}")
        target = ROOT.parent / name
        target.parent.mkdir(parents=True, exist_ok=True)
        extracted = archive.extractfile(member)
        if extracted is None:
            raise SystemExit(f"missing overlay body: {name}")
        target.write_bytes(extracted.read())
        print(f"build18 wrote {name} ({target.stat().st_size} bytes)")

checks = {
    "MeloX/Features/Player/PlayerSheet/PlayerSheetController.swift": [
        "showsSharedMorphArtwork",
        "withAnimation(",
    ],
    "MeloX/Features/Player/PlayerSheet/PlayerSheetOverlay.swift": [
        "PlayerSheetPreview",
        "PlayerSheetTargetArtworkProbe",
        "usesMaterial: false",
    ],
    "MeloX/Features/Player/NowPlaying/NowPlayingView.swift": [
        "embeddedSafeAreaInsets",
    ],
    "MeloX/App/ContentView.swift": [
        "showsPhoneFloatingMiniPlayer",
        "PlayerChromeState",
    ],
    "MeloX/App/MeloXApp.swift": [
        "forcesDarkChrome",
    ],
}
for rel, needles in checks.items():
    text = (ROOT.parent / rel).read_text(encoding="utf-8")
    for needle in needles:
        if needle not in text:
            raise SystemExit(f"build18 check missing {needle!r} in {rel}")
print("build18 overlay applied and verified")
