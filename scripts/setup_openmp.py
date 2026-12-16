"""Extract a checksum-pinned OpenMP bottle locally; never install a global formula."""

import json
import platform
import subprocess
import tarfile
from pathlib import Path
from tempfile import TemporaryDirectory

from bandgap_atlas.data import sha256, write_json

root = Path(__file__).resolve().parents[1]
expected = "0bc81e61efc7da093375230006561ed75891106adbe19e130940a2f5f368a66f"
expected_runtime = "e2c9898f711b7c046d5e0773940114d76ba4b991c98db374a98de6bd0edbfb26"
target = root / ".cache/openmp/libomp/23.1.6/lib/libomp.dylib"
if platform.system() == "Darwin" and platform.machine() == "arm64":
    if not target.exists():
        # The moving Homebrew formula may no longer match the approved bottle.
        # Fetch that immutable digest with an anonymous, pull-only registry token.
        curl = ["curl", "--fail", "--silent", "--show-error", "--max-time", "90"]
        auth = "https://ghcr.io/token?service=ghcr.io&scope=repository:homebrew/core/libomp:pull"
        token = json.loads(subprocess.check_output([*curl, auth]))["token"]
        with TemporaryDirectory() as tmp:
            bottle = Path(tmp) / "libomp.tar.gz"
            subprocess.run(
                [*curl, "--location", "--proto", "=https", "--header", "@-",
                 "--output", str(bottle),
                 "https://ghcr.io/v2/homebrew/core/libomp/blobs/sha256:" + expected],
                input=f"Authorization: Bearer {token}\n", text=True, check=True,
            )
            if sha256(bottle) != expected:
                raise ValueError("OpenMP bottle differs from approved pinned version")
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
