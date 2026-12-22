"""Extract a checksum-pinned OpenMP bottle locally; never install a global formula."""

import json
import platform
import tarfile
from pathlib import Path
from urllib.request import Request, urlopen

from bandgap_atlas.data import sha256, write_json

root = Path(__file__).resolve().parents[1]
expected = "0bc81e61efc7da093375230006561ed75891106adbe19e130940a2f5f368a66f"
expected_runtime = "e2c9898f711b7c046d5e0773940114d76ba4b991c98db374a98de6bd0edbfb26"
target = root / ".cache/openmp/libomp/23.1.6/lib/libomp.dylib"


def fetch_bottle():
    """Request an anonymous pull for the original bottle, independent of brew updates."""
    url = "https://ghcr.io/token?service=ghcr.io&scope=repository:homebrew/core/libomp:pull"
    with urlopen(url, timeout=30) as response:
        token = json.load(response)["token"]
    request = Request(f"https://ghcr.io/v2/homebrew/core/libomp/blobs/sha256:{expected}")
    request.add_unredirected_header("Authorization", "Bearer " + token)
    with urlopen(request, timeout=60) as response:
        return response.read(8_000_000)


if platform.system() == "Darwin" and platform.machine() == "arm64":
    if not target.exists():
        bottle = root / ".cache/openmp" / f"{expected}.tar.gz"
        bottle.parent.mkdir(parents=True, exist_ok=True)
        if not bottle.is_file() or sha256(bottle) != expected:
            bottle.write_bytes(fetch_bottle())
        if sha256(bottle) != expected:
            raise ValueError("OpenMP bottle differs from approved pinned version; investigate")
        with tarfile.open(bottle) as archive:
            archive.extractall(root / ".cache/openmp", filter="data")
    if sha256(target) != expected_runtime:
        raise ValueError("Local OpenMP runtime checksum mismatch; investigate")
    write_json(root / "results/manifests/openmp.json", {
        "runtime": "LLVM OpenMP 23.1.6", "source": "Homebrew arm64_tahoe libomp bottle",
        "bottle_sha256": expected, "runtime_sha256": sha256(target),
        "installation": "project-local .cache/openmp; no global installation",
        "license": "Apache-2.0 WITH LLVM-exception; licence retained inside extracted bottle",
    })
    print("Verified local OpenMP runtime", sha256(target))
