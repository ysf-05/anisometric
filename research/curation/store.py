"""Persistent local human-adjudication state. No predictive model/service calls."""

import calendar
import hashlib
import json
import math
import os
import re
import sqlite3
import threading
import time
from contextlib import contextmanager
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / "results/milestone8e1b0/local"
POLICY = json.loads((Path(__file__).parent / "policy.json").read_text())
CRITERIA = POLICY["criteria"]
STATES = POLICY["states"]
ERROR_TAGS = [
    "wrong_formula",
    "wrong_value_or_units",
    "range_or_ambiguous_value",
    "calculated",
    "quoted_history",
    "noncomparable_sample",
    "temporal_uncertainty",
    "duplicate",
    "missing_provenance",
    "access_or_permissions",
    "other",
]
FIELDS = {
    "reviewer",
    "decision",
    "criteria",
    "duplicate_status",
    "duplicate_of",
    "reason",
    "source_locations",
    "original_measurement_doi",
    "first_reported_date",
    "verified_formula",
    "verified_value",
    "verified_units",
    "measurement_method",
    "transition",
    "sample_form",
    "phase",
    "temperature",
    "pressure",
    "error_tags",
    "effort_complete",
}
TEXT_FIELDS = FIELDS - {"criteria", "error_tags", "effort_complete"}


class ReviewError(ValueError):
    def __init__(self, code, message, status=422):
        super().__init__(message)
        self.code = code
        self.status = status


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(encoded(value).encode()).hexdigest()


def defaults():
    return {key: "" for key in TEXT_FIELDS} | {
        "decision": "pending",
        "criteria": {key: "unknown" for key in CRITERIA},
        "duplicate_status": "unknown",
        "transition": "unknown",
        "error_tags": [],
        "effort_complete": False,
    }


def initial_settings():
    return {
        "cutoff": POLICY["proposed_temporal_cutoff_inclusive"],
        "confirmed": False,
        "reviewer": None,
        "qualification": "Proposed cutoff from draft; researcher confirmation required before eligibility. No observation is reviewed.",
    }


def canonical_identity(formula):
    # Reuse only frozen bounded formula validation; never instantiate Engine/ScientificService.
    from bandgap_engine.formulas import validate_formula
    from bandgap_engine.schemas import BANDGAP, RequestError

    try:
        row = validate_formula(formula, BANDGAP)
    except RequestError as exc:
        raise ReviewError(
            "verified_formula",
            "Verified formula is unsupported by the frozen identity policy; leave uncertain or record the issue.",
        ) from exc
    return {"canonical_id": row["canonical_id"], "chemical_system": row["chemical_system"]}


def doi(value):
    cleaned = re.sub(
        r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", value.strip(), flags=re.I
    ).lower()
    if not re.fullmatch(r'10\.\d{4,9}/[^\s<>"\x00-\x1f]{1,480}', cleaned):
        raise ReviewError(
            "measurement_doi",
            "Supply an original measurement DOI, or keep the observation unresolved.",
        )
    return cleaned


def partial_date(value):
    if not re.fullmatch(r"\d{4}(?:-\d{2}(?:-\d{2})?)?", value):
        raise ReviewError(
            "measurement_date", "Use YYYY, YYYY-MM or YYYY-MM-DD; do not invent missing precision."
        )
    parts = list(map(int, value.split("-")))
    year = parts[0]
    try:
        lower = date(year, parts[1] if len(parts) > 1 else 1, parts[2] if len(parts) > 2 else 1)
        upper = date(
            year,
            parts[1] if len(parts) > 1 else 12,
            parts[2]
            if len(parts) > 2
            else calendar.monthrange(year, parts[1] if len(parts) > 1 else 12)[1],
        )
    except ValueError as exc:
        raise ReviewError("measurement_date", "Invalid calendar date.") from exc
    return lower, upper


class Store:
    def __init__(
        self,
        path,
        identity_validator=canonical_identity,
        clock=time.time,
        allow_test_path=False,
        recover_timers=True,
    ):
        self.path = Path(path)
        self.identity_validator = identity_validator
        self.clock = clock
        self.lock = threading.RLock()
        if not allow_test_path and not self.path.resolve().is_relative_to(LOCAL):
            raise ReviewError(
                "local_path", "The decision database must remain under ignored curation local/."
            )
        if not self.path.is_file():
            raise ReviewError(
                "missing_database", "Initialise a new local workflow before serving it."
            )
        with self.connection() as db:
            if db.execute("pragma integrity_check").fetchone()[0] != "ok":
                raise ReviewError(
                    "database_integrity", "Database integrity failed; preserve it for recovery."
                )
            if db.execute("select count(*) from source").fetchone()[0] != 1:
                raise ReviewError("source_integrity", "Expected one immutable source snapshot.")
            source = db.execute("select payload,sha256 from source").fetchone()
            if (
                not source
                or hashlib.sha256(source["payload"].encode()).hexdigest() != source["sha256"]
            ):
                raise ReviewError("source_integrity", "Prepared source snapshot changed.")
            self.source = json.loads(source["payload"])
            if (
                self.source.get("contract") != "anisometric-curation-input-v1"
                or len(self.source["records"]) != 100
            ):
                raise ReviewError("source_integrity", "Expected original100 pilot snapshot.")
            records = self.source["records"]
            if any(
                r["record_id"]
                != digest(
                    {
                        "pilot_sha256": POLICY["pilot_sha256"],
                        "order": r["pilot_order"],
                        "source_row_index": r["source_row_index"],
                    }
                )
                for r in records
            ):
                raise ReviewError(
                    "source_integrity",
                    "Record identities do not match their original source/order.",
                )
            if [r["pilot_order"] for r in records] != list(range(100)) or len(
                {r["record_id"] for r in records}
            ) != 100:
                raise ReviewError("source_integrity", "Record selection/order/identity mismatch.")
            if (
                self.source["pilot_sha256"] != POLICY["pilot_sha256"]
                or self.source["policy"] != POLICY
            ):
                raise ReviewError(
                    "policy_integrity", "Pilot/policy differs; never silently change the study."
                )
            self.records = {row["record_id"]: row for row in records}
            self.ids = [r["record_id"] for r in records[:20]]
            self.verify_audit(db)
            # Browser/server restarts cannot accrue unattended time.
            for timer in (
                db.execute("select * from timers where active=1").fetchall()
                if recover_timers
                else []
            ):
                db.execute(
                    "update timers set active=0,last_tick=null where record_id=?",
                    (timer["record_id"],),
                )
                self.event(
                    db,
                    "timer_restart_pause",
                    timer["record_id"],
                    {"timer_snapshot": self.timer_snapshot(db, timer["record_id"])},
                )
        self.path.chmod(0o600)

    @classmethod
    def initialize(cls, path, prepared, *, allow_test_path=False):
        path = Path(path)
        if path.exists():
            raise ReviewError("exists", "Refusing to overwrite a database or prior reviews.")
        if not allow_test_path and not path.resolve().is_relative_to(LOCAL):
            raise ReviewError("local_path", "Use ignored curation local storage.")
        payload = prepared.read_text() if isinstance(prepared, Path) else encoded(prepared)
        value = json.loads(payload)
        if value.get("contract") != "anisometric-curation-input-v1":
            raise ReviewError("source_integrity", "Invalid prepared source contract.")
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        path.parent.chmod(0o700)
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)
        try:
            with sqlite3.connect(path) as db:
                db.executescript("""
                create table source(payload text not null,sha256 text not null);
                create table settings(id integer primary key check(id=1),payload text not null);
                create table reviews(record_id text primary key,version integer not null,status text not null,data text not null,draft text,identity text,human integer not null,confirmed integer not null);
                create table timers(record_id text primary key,total real not null default 0,reported real not null default 0,active integer not null default 0,last_tick real);
                create table audit(seq integer primary key,at text not null,kind text not null,record_id text,payload text not null,previous text not null,sha256 text not null);
                create trigger source_no_update before update on source begin select raise(abort,'immutable source'); end;
                create trigger source_no_delete before delete on source begin select raise(abort,'immutable source'); end;
                create trigger audit_no_update before update on audit begin select raise(abort,'append-only audit'); end;
                create trigger audit_no_delete before delete on audit begin select raise(abort,'append-only audit'); end;
                """)
                db.execute(
                    "insert into source values(?,?)",
                    (payload, hashlib.sha256(payload.encode()).hexdigest()),
                )
                settings = initial_settings()
                db.execute("insert into settings values(1,?)", (encoded(settings),))
                for row in value["records"][:20]:
                    db.execute(
                        "insert into reviews values(?,0,?,?,?,?,0,0)",
                        (row["record_id"], "pending", encoded(defaults()), None, None),
                    )
                    db.execute("insert into timers(record_id) values(?)", (row["record_id"],))
        except Exception:
            path.unlink(missing_ok=True)
            raise
        return cls(path, allow_test_path=allow_test_path)

    @contextmanager
    def connection(self):
        with self.lock:
            db = sqlite3.connect(self.path, timeout=2)
            db.row_factory = sqlite3.Row
            db.execute("pragma foreign_keys=on")
            try:
                db.execute("begin immediate")
                yield db
                db.commit()
            except Exception:
                db.rollback()
                raise
            finally:
                db.close()

    def scoped(self, record_id):
        if record_id not in self.ids:
            raise ReviewError(
                "scope",
                "Only the original first20 are reviewable; other records are retained without reselection.",
                404,
            )

    def snapshot(self, db, record_id):
        row = dict(db.execute("select * from reviews where record_id=?", (record_id,)).fetchone())
        return row

    def timer_snapshot(self, db, record_id):
        return dict(db.execute("select * from timers where record_id=?", (record_id,)).fetchone())

    def event(self, db, kind, record_id, payload):
        previous = db.execute("select seq,sha256 from audit order by seq desc limit 1").fetchone()
        seq = previous["seq"] + 1 if previous else 1
        prev = previous["sha256"] if previous else "0" * 64
        at = datetime.fromtimestamp(self.clock(), timezone.utc).isoformat()
        value = {
            "seq": seq,
            "at": at,
            "kind": kind,
            "record_id": record_id,
            "payload": payload,
            "previous": prev,
        }
        db.execute(
            "insert into audit values(?,?,?,?,?,?,?)",
            (seq, at, kind, record_id, encoded(payload), prev, digest(value)),
        )

    def verify_audit(self, db):
        if any(
            {r[0] for r in db.execute("select record_id from " + table)} != set(self.ids)
            for table in ["reviews", "timers"]
        ):
            raise ReviewError(
                "audit_integrity", "Review/time population differs from original first20."
            )
        previous = "0" * 64
        last_reviews = {}
        last_timers = {}
        last_settings = None
        for expected, row in enumerate(db.execute("select * from audit order by seq"), 1):
            if row["record_id"] is not None and row["record_id"] not in self.ids:
                raise ReviewError("audit_integrity", "Audit contains an out-of-window identity.")
            payload = json.loads(row["payload"])
            value = {
                "seq": row["seq"],
                "at": row["at"],
                "kind": row["kind"],
                "record_id": row["record_id"],
                "payload": payload,
                "previous": row["previous"],
            }
            if (
                row["seq"] != expected
                or row["previous"] != previous
                or digest(value) != row["sha256"]
            ):
                raise ReviewError(
                    "audit_integrity",
                    "Decision audit chain failed; preserve files and inspect before resuming.",
                )
            previous = row["sha256"]
            if "review_snapshot" in payload:
                last_reviews[row["record_id"]] = payload["review_snapshot"]
            if "timer_snapshot" in payload:
                last_timers[row["record_id"]] = payload["timer_snapshot"]
            if "settings_snapshot" in payload:
                last_settings = payload["settings_snapshot"]
        for record_id in self.ids:
            current = self.snapshot(db, record_id)
            if record_id in last_reviews:
                if current != last_reviews[record_id]:
                    raise ReviewError(
                        "audit_integrity", "Review state differs from the append-only trail."
                    )
            elif (
                current["version"] != 0
                or current["status"] != "pending"
                or current["human"]
                or current["confirmed"]
                or json.loads(current["data"]) != defaults()
                or current["draft"] is not None
                or current["identity"] is not None
            ):
                raise ReviewError("audit_integrity", "Unrecorded decision state detected.")
            timer = self.timer_snapshot(db, record_id)
            if record_id in last_timers and timer != last_timers[record_id]:
                raise ReviewError("audit_integrity", "Time state differs from the audit trail.")
            if record_id not in last_timers and (
                timer["total"]
                or timer["reported"]
                or timer["active"]
                or timer["last_tick"] is not None
            ):
                raise ReviewError("audit_integrity", "Unrecorded time state.")
        settings = json.loads(db.execute("select payload from settings").fetchone()[0])
        if last_settings is not None and settings != last_settings:
            raise ReviewError("audit_integrity", "Study settings differ from the trail.")
        if last_settings is None and settings != initial_settings():
            raise ReviewError("audit_integrity", "Unrecorded cutoff confirmation.")

    def settings(self):
        with self.connection() as db:
            return json.loads(db.execute("select payload from settings").fetchone()[0])

    def configure(self, body):
        if (
            set(body) != {"cutoff", "reviewer", "attestation"}
            or body["attestation"] is not True
            or not isinstance(body["reviewer"], str)
            or not body["reviewer"].strip()
            or len(body["reviewer"]) > 128
        ):
            raise ReviewError(
                "settings", "Explicit researcher role and cutoff acknowledgement required."
            )
        try:
            cutoff = date.fromisoformat(body["cutoff"])
        except (ValueError, TypeError) as exc:
            raise ReviewError("cutoff", "Use an explicit YYYY-MM-DD temporal cutoff.") from exc
        with self.connection() as db:
            current = json.loads(db.execute("select payload from settings").fetchone()[0])
            if (
                db.execute('select count(*) from audit where kind="submit"').fetchone()[0]
                and str(cutoff) != current["cutoff"]
            ):
                raise ReviewError(
                    "cutoff_locked",
                    "The cutoff is frozen after the first adjudication; a different study needs a new preserved workflow.",
                )
            value = {
                "cutoff": str(cutoff),
                "confirmed": True,
                "reviewer": body["reviewer"].strip(),
                "qualification": "Researcher-acknowledged temporal criterion only; no observation confirmed.",
            }
            db.execute("update settings set payload=?", (encoded(value),))
            self.event(db, "settings", None, {"settings_snapshot": value})
            return value

    def record(self, record_id):
        self.scoped(record_id)
        with self.connection() as db:
            review = self.snapshot(db, record_id)
            timer = self.timer_snapshot(db, record_id)
        return {
            "record": self.records[record_id],
            "review": {
                **review,
                "data": json.loads(review["data"]),
                "draft": json.loads(review["draft"]) if review["draft"] else None,
                "identity": json.loads(review["identity"]) if review["identity"] else None,
            },
            "timer": timer,
        }

    def validate(self, data):
        if not isinstance(data, dict) or set(data) != FIELDS:
            raise ReviewError(
                "fields",
                "Review fields must match the curation form; source/model/path fields are never accepted.",
            )
        if any(
            not isinstance(data[key], str)
            or len(data[key])
            > (
                4000
                if key in ["reason", "source_locations"]
                else 2000
                if key == "verified_formula"
                else 256
            )
            for key in TEXT_FIELDS
        ):
            raise ReviewError("text_limit", "Review text type or length is unsupported.")
        if len(data["reviewer"]) > 128:
            raise ReviewError("reviewer", "Reviewer role exceeds128 characters.")
        if (
            data["decision"] not in STATES
            or data["duplicate_status"] not in ["unknown", "distinct", "duplicate"]
            or data["transition"] not in ["unknown", "direct", "indirect", "mixed", "not_reported"]
        ):
            raise ReviewError("state", "Unknown review state, transition or duplicate designation.")
        if (
            not isinstance(data["criteria"], dict)
            or set(data["criteria"]) != set(CRITERIA)
            or any(value not in ["unknown", "yes", "no"] for value in data["criteria"].values())
        ):
            raise ReviewError("criteria", "Every criterion must be yes/no/unknown.")
        if (
            type(data["effort_complete"]) is not bool
            or not isinstance(data["error_tags"], list)
            or len(data["error_tags"]) > len(ERROR_TAGS)
            or any(not isinstance(value, str) for value in data["error_tags"])
            or len(set(data["error_tags"])) != len(data["error_tags"])
            or any(value not in ERROR_TAGS for value in data["error_tags"])
        ):
            raise ReviewError("tags", "Unsupported review tags or time-completeness value.")
        return data

    def duplicate_check(self, db, record_id, data):
        target = data["duplicate_of"]
        if data["duplicate_status"] == "duplicate":
            if target not in self.records or target == record_id:
                raise ReviewError(
                    "duplicate",
                    "Choose a different retained pilot record, without deleting or merging either row.",
                )
            visited = {record_id}
            cursor = target
            while cursor in self.ids:
                if cursor in visited:
                    raise ReviewError("duplicate_cycle", "Duplicate links cannot form a cycle.")
                visited.add(cursor)
                current = json.loads(
                    db.execute("select data from reviews where record_id=?", (cursor,)).fetchone()[
                        0
                    ]
                )
                if current["duplicate_status"] != "duplicate":
                    break
                cursor = current["duplicate_of"]
        elif target:
            raise ReviewError(
                "duplicate", "A duplicate target needs an explicit duplicate judgement."
            )

    def save(self, record_id, body, submit=False):
        self.scoped(record_id)
        allowed = (
            {"expected_version", "data", "attestation"} if submit else {"expected_version", "data"}
        )
        if set(body) != allowed or type(body["expected_version"]) is not int:
            raise ReviewError("fields", "Use the current record version and explicit form fields.")
        data = self.validate(body["data"])
        with self.connection() as db:
            current = self.snapshot(db, record_id)
            if current["version"] != body["expected_version"]:
                raise ReviewError(
                    "stale_review",
                    "Another tab changed this record. Reload before saving; your form has not been applied.",
                    409,
                )
            if not submit:
                db.execute(
                    "update reviews set draft=?,version=version+1 where record_id=?",
                    (encoded(data), record_id),
                )
                self.event(
                    db, "draft", record_id, {"review_snapshot": self.snapshot(db, record_id)}
                )
            else:
                if (
                    body["attestation"] is not True
                    or not data["reviewer"].strip()
                    or not data["reason"].strip()
                    or not data["source_locations"].strip()
                ):
                    raise ReviewError(
                        "human_action",
                        "Explicit record-specific human attestation, reviewer role, reasons and source/access location are required. Automation cannot confirm reviews.",
                    )
                self.duplicate_check(db, record_id, data)
                identity = None
                eligible = data["decision"] == "eligible"
                if eligible:
                    settings = json.loads(db.execute("select payload from settings").fetchone()[0])
                    if not settings["confirmed"]:
                        raise ReviewError(
                            "cutoff_unconfirmed",
                            "Researcher confirmation of the proposed temporal cutoff is required first.",
                        )
                    if (
                        any(value != "yes" for value in data["criteria"].values())
                        or data["duplicate_status"] != "distinct"
                    ):
                        raise ReviewError(
                            "eligibility",
                            "Eligible needs every evidence criterion explicitly yes and a distinct-measurement judgement.",
                        )
                    if not all(
                        data[key].strip()
                        for key in [
                            "verified_formula",
                            "verified_value",
                            "verified_units",
                            "original_measurement_doi",
                            "first_reported_date",
                        ]
                    ):
                        raise ReviewError(
                            "eligible_metadata",
                            "Eligible needs verified formula/value/units and original measurement DOI/date, not just extraction metadata.",
                        )
                    doi(data["original_measurement_doi"])
                    lower, _ = partial_date(data["first_reported_date"])
                    if (
                        lower < date.fromisoformat(settings["cutoff"])
                        or lower > datetime.fromtimestamp(self.clock(), timezone.utc).date()
                    ):
                        raise ReviewError(
                            "measurement_date",
                            "Original reporting date does not establish the agreed temporal criterion; keep uncertain if precision is insufficient.",
                        )
                    try:
                        value = float(data["verified_value"])
                    except ValueError as exc:
                        raise ReviewError(
                            "verified_value",
                            "The draft positive-singleton primary requires a positive finite scalar; retain ranges/unknowns as uncertain or excluded.",
                        ) from exc
                    if not math.isfinite(value) or value <= 0:
                        raise ReviewError(
                            "verified_value",
                            "The draft primary requires a positive finite singleton; zero is not a metallicity diagnosis.",
                        )
                    identity = self.identity_validator(data["verified_formula"])
                if (
                    data["decision"] == "access_blocked"
                    and data["criteria"]["source_access"] == "yes"
                ):
                    raise ReviewError(
                        "access_state",
                        "Access-blocked and successful source access are inconsistent.",
                    )
                db.execute(
                    "update reviews set version=version+1,status=?,data=?,draft=null,identity=?,human=?,confirmed=? where record_id=?",
                    (
                        data["decision"],
                        encoded(data),
                        encoded(identity) if identity else None,
                        int(data["decision"] != "pending"),
                        int(eligible),
                        record_id,
                    ),
                )
                self.pause_timer(db, record_id)
                self.event(
                    db,
                    "submit",
                    record_id,
                    {"human_attestation": True, "review_snapshot": self.snapshot(db, record_id)},
                )
        return self.record(record_id)

    def pause_timer(self, db, record_id):
        timer = self.timer_snapshot(db, record_id)
        now = self.clock()
        delta = (
            now - timer["last_tick"] if timer["active"] and timer["last_tick"] is not None else 0
        )
        delta = delta if 0 <= delta <= 30 else 0
        db.execute(
            "update timers set total=total+?,active=0,last_tick=null where record_id=?",
            (delta, record_id),
        )
        self.event(
            db, "timer_pause", record_id, {"timer_snapshot": self.timer_snapshot(db, record_id)}
        )

    def time_action(self, record_id, body):
        self.scoped(record_id)
        action = body.get("action")
        if action not in ["start", "heartbeat", "pause", "report"]:
            raise ReviewError("timer", "Unknown time action.")
        with self.connection() as db:
            if action == "report":
                if (
                    set(body) != {"action", "seconds", "reason", "reviewer"}
                    or type(body["seconds"]) not in [int, float]
                    or not math.isfinite(body["seconds"])
                    or not 0 < body["seconds"] <= 28800
                    or not isinstance(body["reason"], str)
                    or not body["reason"].strip()
                    or len(body["reason"]) > 1000
                    or not isinstance(body["reviewer"], str)
                    or not body["reviewer"].strip()
                    or len(body["reviewer"]) > 128
                ):
                    raise ReviewError(
                        "reported_time",
                        "Explicit positive off-tool time, reviewer role and reason are required.",
                    )
                db.execute(
                    "update timers set reported=reported+? where record_id=?",
                    (body["seconds"], record_id),
                )
                self.event(
                    db,
                    "human_reported_time",
                    record_id,
                    body | {"timer_snapshot": self.timer_snapshot(db, record_id)},
                )
            else:
                if set(body) != {"action"}:
                    raise ReviewError("timer", "Unexpected timer fields.")
                if action == "pause":
                    self.pause_timer(db, record_id)
                elif action == "start":
                    for timer in db.execute("select * from timers where active=1").fetchall():
                        self.pause_timer(db, timer["record_id"])
                    db.execute(
                        "update timers set active=1,last_tick=? where record_id=?",
                        (self.clock(), record_id),
                    )
                    self.event(
                        db,
                        "timer_start",
                        record_id,
                        {"timer_snapshot": self.timer_snapshot(db, record_id)},
                    )
                else:
                    timer = self.timer_snapshot(db, record_id)
                    delta = (
                        self.clock() - timer["last_tick"]
                        if timer["active"] and timer["last_tick"] is not None
                        else -1
                    )
                    if 0 <= delta <= 30:
                        db.execute(
                            "update timers set total=total+?,last_tick=? where record_id=?",
                            (delta, self.clock(), record_id),
                        )
                    else:
                        db.execute(
                            "update timers set active=0,last_tick=null where record_id=?",
                            (record_id,),
                        )
                    self.event(
                        db,
                        "timer_tick",
                        record_id,
                        {"timer_snapshot": self.timer_snapshot(db, record_id)},
                    )
            return self.timer_snapshot(db, record_id)

    def summary(self):
        with self.connection() as db:
            reviews = [dict(row) for row in db.execute("select * from reviews")]
            timers = {row["record_id"]: dict(row) for row in db.execute("select * from timers")}
            events = db.execute("select count(*) from audit").fetchone()[0]
            settings = json.loads(db.execute("select payload from settings").fetchone()[0])
        counts = {state: sum(row["status"] == state for row in reviews) for state in STATES}
        complete = sum(counts[s] for s in STATES if s != "pending") == 20
        eligible = [row for row in reviews if row["confirmed"]]
        identities = [json.loads(row["identity"]) for row in eligible]
        result = {
            "contract": "anisometric-curation-progress-v1",
            "pilot_records": 100,
            "initial_window": 20,
            "order": "Original seeded first20, blocked/rejected retained",
            "counts": counts,
            "human_adjudicated": sum(row["human"] for row in reviews),
            "independently_human_confirmed_eligible": len(eligible),
            "verified_unique_compositions": len({row["canonical_id"] for row in identities}),
            "verified_unique_systems": len({row["chemical_system"] for row in identities}),
            "drafts": sum(row["draft"] is not None for row in reviews),
            "audit_events": events,
            "cutoff": {key: value for key, value in settings.items() if key != "reviewer"},
            "tool_timer_seconds": sum(t["total"] for t in timers.values()),
            "human_reported_off_tool_seconds": sum(t["reported"] for t in timers.values()),
            "initial20_complete": complete,
            "initial20_report": None,
            "no_predictions_or_scientific_performance_metrics": True,
            "qualification": "Human entries require explicit attestation but local software cannot prove reviewer identity or attention. Automated source assistance never counts as a confirmation.",
        }
        if complete:
            n = 20
            p = counts["eligible"] / n
            z = 1.959963984540054
            den = 1 + z * z / n
            center = (p + z * z / (2 * n)) / den
            half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
            data = [json.loads(row["data"]) for row in reviews]
            seconds = [
                timers[row["record_id"]]["total"] + timers[row["record_id"]]["reported"]
                for row in reviews
            ]
            effort_complete = all(d["effort_complete"] for d in data) and all(
                s > 0 for s in seconds
            )
            result["initial20_report"] = {
                "eligible_count": counts["eligible"],
                "excluded_count": counts["excluded"],
                "uncertain_count": counts["uncertain"],
                "access_blocked_count": counts["access_blocked"],
                "denominator": 20,
                "source_access_success_count": sum(
                    d["criteria"]["source_access"] == "yes" for d in data
                ),
                "source_access_success_fraction": sum(
                    d["criteria"]["source_access"] == "yes" for d in data
                )
                / 20,
                "common_human_recorded_errors": {
                    tag: sum(tag in d["error_tags"] for d in data) for tag in ERROR_TAGS
                },
                "reviewer_supplied_provenance_completeness": {
                    key: sum(bool(d[key].strip()) for d in data)
                    for key in [
                        "original_measurement_doi",
                        "first_reported_date",
                        "measurement_method",
                        "phase",
                        "sample_form",
                        "temperature",
                        "pressure",
                        "source_locations",
                    ]
                },
                "confirmed_record_retention_fraction": p,
                "descriptive_wilson95": [max(0, center - half), min(1, center + half)],
                "possible_fraction_including_unresolved_access_or_uncertainty": (
                    counts["eligible"] + counts["uncertain"] + counts["access_blocked"]
                )
                / 20,
                "recorded_total_seconds": sum(seconds),
                "effort_complete_records": sum(d["effort_complete"] for d in data),
                "remaining80_workload_seconds": 80 * sum(seconds) / 20 if effort_complete else None,
                "workload_available": effort_complete,
                "qualification": "Preliminary record-weighted20-case curation retention, not model performance or a cohort-composition yield. Wilson interval assumes independent Bernoulli observations and is not dependence-adjusted; duplicate/publication/system dependence limits interpretation. Blocked/rejected/uncertain remain in20. Workload uses all20 actual recorded tool+self-reported time only if each reviewer attests completeness; otherwise unavailable.",
            }
        return result

    def queue(self):
        with self.connection() as db:
            statuses = {
                r["record_id"]: {
                    "status": r["status"],
                    "version": r["version"],
                    "draft": r["draft"] is not None,
                }
                for r in db.execute("select * from reviews")
            }
        return [
            {"record_id": key, "pilot_order": self.records[key]["pilot_order"], **statuses[key]}
            for key in self.ids
        ]

    def export_local(self):
        directory = self.path.parent / "exports"
        directory.mkdir(exist_ok=True, mode=0o700)
        name = (
            "decisions-"
            + datetime.fromtimestamp(self.clock(), timezone.utc).strftime("%Y%m%dT%H%M%S")
            + "-"
            + os.urandom(4).hex()
            + ".json"
        )
        path = directory / name
        with self.connection() as db:
            self.verify_audit(db)
            payload = {
                "pilot_sha256": self.source["pilot_sha256"],
                "first20_record_order": self.ids,
                "settings": json.loads(db.execute("select payload from settings").fetchone()[0]),
                "reviews": [dict(row) for row in db.execute("select * from reviews")],
                "timers": [dict(row) for row in db.execute("select * from timers")],
                "audit": [dict(row) for row in db.execute("select * from audit order by seq")],
            }
        path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
        path.chmod(0o600)
        return {
            "file": name,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "qualification": "Private decision/audit export saved beside the ignored database; never commit it.",
        }
