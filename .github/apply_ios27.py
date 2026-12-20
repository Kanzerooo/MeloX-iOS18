import base64
import io
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
payload = (ROOT / "ios27_payload.b64").read_text(encoding="utf-8")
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
