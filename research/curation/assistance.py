"""Optional private review briefs, separate from immutable inputs and human decisions."""

import hashlib
import json

from research.curation.evidence import POLICY, digest
from research.curation.store import ReviewError


def record_assistance(store, record_id):
    """Read only the fixed, checksum-bound local packet; never write a review."""
    if record_id not in store.ids:
        raise ReviewError("first20", "Only the original first20 have review briefs.", 404)
    folder = store.path.parent / "assistance"
    path = folder / "packet.json"
    if not path.exists():
        return None
    try:
        if path.stat().st_size > 2_000_000:
            raise ValueError("Bound exceeded")
        raw = path.read_bytes()
        receipt = json.loads((folder / "receipt.json").read_text())
        packet = json.loads(raw)
        if (
            hashlib.sha256(raw).hexdigest() != receipt["packet_sha256"]
            or packet["contract"] != "anisometric-curation-assistance-v1"
            or packet["pilot_sha256"] != POLICY["pilot_sha256"]
            or packet["source_snapshot_digest"] != digest(store.source)
            or len(packet["records"]) != 20
            or [r["record_id"] for r in packet["records"]] != store.ids
            or [r["pilot_order"] for r in packet["records"]] != list(range(20))
        ):
            raise ValueError("Identity, selection or checksum mismatch")
        return packet["records"][store.ids.index(record_id)]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise ReviewError(
            "assistance_integrity",
            "Review brief integrity failed. Preserve the packet; no decision was changed.",
            503,
        ) from exc
