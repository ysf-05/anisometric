"use strict";
const $ = (id) => document.getElementById(id);
const form = $("review-form");
const token = document.querySelector('meta[name="curation-token"]').content;
const criteria = {
  formula_association: "Correct formula-to-property association",
  original_measurement:
    "Original experiment, rather than calculation or quoted history",
  after_cutoff: "Original measurement first reported after the agreed cutoff",
  comparability:
    "Measurement and sample comparable with the draft primary population",
  provenance: "Sufficient original measurement provenance",
  permissions: "Applicable research-use permissions established",
  source_access:
    "Relevant original source successfully accessed (separate from experimental eligibility)",
};
const tags = [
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
];
const textFields = [
  "reviewer",
  "decision",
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
];
let queue = [],
  retainedTargets = [],
  current = null,
  generation = 0,
  controller,
  dirty = false,
  busy = false,
  reviewerRole = "";
function node(tag, text) {
  const n = document.createElement(tag);
  if (text !== undefined) n.textContent = text;
  return n;
}
function show(value) {
  return value === null ||
    value === undefined ||
    value === "" ||
    (Array.isArray(value) &&
      (!value.length ||
        value.every((v) => v === null || v === undefined || v === "")))
    ? "Unavailable"
    : typeof value === "object"
      ? JSON.stringify(value)
      : String(value);
}
function line(parent, label, value) {
  parent.append(node("p", label + ": " + show(value)));
}
function doiLink(parent, doi) {
  if (
    typeof doi !== "string" ||
    !/^10\.\d{4,9}\/[^\s<>"\x00-\x1f]{1,480}$/i.test(doi)
  ) {
    parent.append(node("span", "DOI unavailable"));
    return;
  }
  const a = node("a", doi);
  a.href =
    "https://doi.org/" + doi.split("/").map(encodeURIComponent).join("/");
  a.target = "_blank";
  a.rel = "noopener noreferrer";
  parent.append(a);
}
function renderBrief(brief) {
  const parent = $("review-brief-content");
  parent.replaceChildren();
  $("review-brief").hidden = !brief;
  if (!brief) return;
  line(parent, "Provisional assessment", brief.assessment);
  line(parent, "Evidence basis", brief.evidence_basis);
  for (const [label, values] of [
    ["Reasons to check", brief.reasoning],
    ["Your remaining checks", brief.review_checks],
  ]) {
    parent.append(node("h4", label));
    const list = node("ul");
    for (const text of values || []) list.append(node("li", text));
    parent.append(list);
  }
  parent.append(node("h4", "Measurement and composition context"));
  for (const detail of brief.details || [])
    line(parent, detail.label, detail.text);
  for (const passage of brief.passages || []) {
    parent.append(node("h4", passage.location));
    line(parent, "Evidence status", passage.basis);
    parent.append(node("blockquote", passage.text));
  }
  for (const source of brief.sources || []) {
    parent.append(node("h4", source.label));
    line(parent, "Access checked", source.access_status);
    line(parent, "Source summary (paraphrase)", source.summary);
    try {
      const url = new URL(source.url);
      if (url.protocol !== "https:" || url.username || url.password) continue;
      const link = node("a", "Open supporting source");
      link.href = url.href;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      parent.append(link);
    } catch {
      line(parent, "Source link", "Unavailable");
    }
  }
}
function problem(error) {
  $("error").textContent =
    error.message || "Local action failed; no decision was substituted.";
  $("error").hidden = false;
}
function clearError() {
  $("error").hidden = true;
}
async function api(path, body, options = {}) {
  const response = await fetch(path, {
    credentials: "same-origin",
    ...options,
    method: body === undefined ? "GET" : "POST",
    headers: {
      "X-Curation-Token": token,
      ...(body === undefined ? {} : { "Content-Type": "application/json" }),
    },
    ...(body === undefined ? {} : { body: JSON.stringify(body) }),
  });
  const value = await response.json();
  if (!response.ok)
    throw new Error(
      (value.error?.code || "local_failure") +
        ": " +
        (value.error?.message || "Local action failed."),
    );
  return value;
}
function lock(value) {
  busy = value;
  document.querySelectorAll("button, input, select, textarea").forEach((n) => {
    n.disabled = value;
  });
  if (!value && current) {
    const i = queue.findIndex((r) => r.record_id === current.record.record_id);
    $("previous").disabled = i === 0;
    $("next").disabled = i === 19;
  }
}
async function action(fn) {
  if (busy) return;
  lock(true);
  clearError();
  try {
    await fn();
  } catch (e) {
    if (e.name !== "AbortError") problem(e);
  } finally {
    lock(false);
  }
}
Object.entries(criteria).forEach(([key, label]) => {
  const l = node("label", label),
    select = node("select");
  select.name = "criterion-" + key;
  ["unknown", "yes", "no"].forEach((value) => {
    const o = node("option", value);
    o.value = value;
    select.append(o);
  });
  l.append(select);
  $("criteria").append(l);
});
tags.forEach((tag) => {
  const l = node("label", tag.replaceAll("_", " ")),
    input = node("input");
  l.className = "check";
  input.type = "checkbox";
  input.name = "tag-" + tag;
  l.prepend(input);
  $("tags").append(l);
});
form.addEventListener("submit", (e) => e.preventDefault());
form.addEventListener("input", () => {
  dirty = true;
  $("attest").checked = false;
});
form.addEventListener("change", () => {
  dirty = true;
  $("attest").checked = false;
});
function data() {
  const d = {};
  textFields.forEach((key) => {
    d[key] = form.elements.namedItem(key).value;
  });
  d.criteria = Object.fromEntries(
    Object.keys(criteria).map((key) => [
      key,
      form.elements.namedItem("criterion-" + key).value,
    ]),
  );
  d.error_tags = tags.filter(
    (key) => form.elements.namedItem("tag-" + key).checked,
  );
  d.effort_complete = form.elements.namedItem("effort_complete").checked;
  return d;
}
function render(value) {
  current = value;
  renderBrief(value.assistance);
  const r = value.record,
    p = r.pilot_row,
    s = p.source_record,
    review = value.review,
    d = review.draft || review.data;
  $("record-title").textContent =
    "Pilot record " + (r.pilot_order + 1) + " of 20";
  $("identity").textContent =
    "Stable local record ID: " +
    r.record_id +
    " · original pilot row " +
    r.source_row_index;
  $("queue").value = r.record_id;
  $("record-state").textContent =
    "Saved adjudication: " +
    review.status +
    (review.draft ? " · separate draft retained" : "") +
    " · version " +
    review.version;
  for (const id of [
    "reported",
    "source",
    "assistance",
    "membership",
    "duplicates",
    "reference-leads",
  ])
    $(id).replaceChildren();
  line($("reported"), "Original extracted composition", s.Composition);
  line($("reported"), "Original extracted name", s.Name);
  line($("reported"), "Extracted value", s.Value);
  line($("reported"), "Extracted units", s.Unit);
  line($("reported"), "Raw source value / units", [s.Raw_value, s.Raw_unit]);
  line(
    $("reported"),
    "Extraction confidence (not verification probability)",
    s.Confidence,
  );
  line($("reported"), "Extractor notes (unverified)", s.Notes);
  line($("reported"), "Measurement method", p.measurement_method);
  line($("reported"), "Direct / indirect transition", null);
  line($("reported"), "Verified phase", p.verified_phase);
  line($("reported"), "Verified sample form", p.verified_sample_form);
  line($("reported"), "Extracted temperature", [
    s.Temperature_value,
    s.Temperature_unit,
  ]);
  line($("reported"), "Verified pressure", p.verified_pressure);
  doiLink($("source"), r.source.doi);
  line(
    $("source"),
    "Source publication date",
    r.source.publication_date?.join("-"),
  );
  line($("source"), "Date qualification", r.source.publication_date_basis);
  line($("source"), "Title", r.source.title);
  line($("source"), "Cached access status", r.source.access_status);
  line($("source"), "Access qualification", r.source.access_qualification);
  line(
    $("source"),
    "Licence metadata (researcher must check applicability)",
    r.source.licence_metadata,
  );
  line($("source"), "Original pilot source location", p.source_locator);
  line($("source"), "Available source locations", r.source.locations);
  $("sentence").textContent = show(s.Text);
  $("article-text").hidden = true;
  $("article-text").textContent = "";
  $("article").hidden = !r.source.cached_article_id;
  line($("assistance"), "Provisional extraction flags", p.lexical_flags);
  line(
    $("assistance"),
    "Historical automated triage, not adjudication",
    p.triage_reason,
  );
  line(
    $("assistance"),
    "Identity qualification",
    p.identity?.normalization_qualification,
  );
  line(
    $("assistance"),
    "Quoted / original / temporal / permissions assessment",
    "Unknown until researcher verifies the experimental source. An exact sentence location may be background discussion, not a new experiment.",
  );
  line(
    $("membership"),
    "Original provisional composition membership",
    r.membership,
  );
  line(
    $("membership"),
    "Qualification",
    "Identity-only overlap. Benchmark absence does not prove an independent measurement. Corrected formulas require renewed identity review.",
  );
  if (!r.duplicate_associations.length)
    line(
      $("duplicates"),
      "Potential associations within seeded100",
      "None found by exact canonical composition; this does not establish distinct measurements.",
    );
  r.duplicate_associations.forEach((a) =>
    line($("duplicates"), "Pilot record " + (a.pilot_order + 1), a),
  );
  const target = form.elements.namedItem("duplicate_of");
  target.replaceChildren();
  const none = node("option", "None");
  none.value = "";
  target.append(none);
  const targets = new Map(
    retainedTargets.map((q) => [q.record_id, q.pilot_order]),
  );
  r.duplicate_associations.forEach((a) =>
    targets.set(a.record_id, a.pilot_order),
  );
  targets.forEach((order, id) => {
    if (id !== r.record_id) {
      const o = node(
        "option",
        "Pilot record " +
          (order + 1) +
          (order >= 20 ? " · retained, locked" : ""),
      );
      o.value = id;
      target.append(o);
    }
  });
  if (d.duplicate_of && !targets.has(d.duplicate_of)) {
    const o = node("option", "Previously recorded retained target");
    o.value = d.duplicate_of;
    target.append(o);
  }
  if (!r.source.cited_measurement_leads.length)
    line($("reference-leads"), "Reference leads", null);
  r.source.cited_measurement_leads.forEach((ref) => {
    const p = node("p", show(ref.reference_id) + " · ");
    doiLink(p, ref.doi);
    p.append(node("span", " · " + ref.qualification));
    $("reference-leads").append(p);
  });
  textFields.forEach((key) => {
    form.elements.namedItem(key).value =
      key === "reviewer" && !d[key] ? reviewerRole : d[key];
  });
  Object.keys(criteria).forEach((key) => {
    form.elements.namedItem("criterion-" + key).value = d.criteria[key];
  });
  tags.forEach((key) => {
    form.elements.namedItem("tag-" + key).checked = d.error_tags.includes(key);
  });
  form.elements.namedItem("effort_complete").checked = d.effort_complete;
  $("attest").checked = false;
  $("save-status").textContent = review.draft
    ? "Resumed saved draft; saved adjudication remains separate."
    : "No unsaved changes.";
  dirty = false;
  renderTimer(value.timer);
}
function renderTimer(t) {
  if (current) current.timer = t;
  $("timer").textContent =
    (t.active ? "Running" : "Paused") +
    " · recorded visible-tool " +
    t.total.toFixed(1) +
    " seconds · separately human-reported " +
    t.reported.toFixed(1) +
    " seconds.";
}
async function refresh() {
  const value = await api("/api/queue");
  queue = value.queue;
  retainedTargets = value.retained_targets || queue;
  reviewerRole = value.settings?.reviewer || reviewerRole;
  if (reviewerRole && current && !form.elements.namedItem("reviewer").value) {
    form.elements.namedItem("reviewer").value = reviewerRole;
    dirty = true;
  }
  const selected = current?.record.record_id;
  $("queue").replaceChildren();
  queue.forEach((r) => {
    const o = node(
      "option",
      r.pilot_order + 1 + " · " + r.status + (r.draft ? " · draft" : ""),
    );
    o.value = r.record_id;
    $("queue").append(o);
  });
  if (selected) $("queue").value = selected;
  const s = value.summary;
  $("progress").textContent =
    s.human_adjudicated +
    "/20 human-adjudicated · " +
    s.independently_human_confirmed_eligible +
    " independently human-confirmed eligible · all 100 retained.";
  $("summary").textContent = JSON.stringify(s, null, 2);
  $("cutoff-status").textContent = s.cutoff.confirmed
    ? "Researcher-acknowledged cutoff: " + s.cutoff.cutoff
    : "Proposed " +
      s.cutoff.cutoff +
      " remains unconfirmed. Eligible decisions are blocked.";
  $("cutoff").value = s.cutoff.cutoff;
}
async function load(id) {
  const g = ++generation;
  controller?.abort();
  controller = new AbortController();
  const value = await api("/api/record/" + id, undefined, {
    signal: controller.signal,
  });
  if (g !== generation) return;
  render(value);
}
async function save() {
  if (!current || !dirty) return;
  const id = current.record.record_id,
    g = generation;
  const value = await api("/api/record/" + id + "/draft", {
    expected_version: current.review.version,
    data: data(),
  });
  if (g !== generation) return;
  render(value);
  $("save-status").textContent =
    "Draft saved locally. No adjudication or independent confirmation created.";
}
async function pause() {
  if (!current) return;
  const id = current.record.record_id,
    g = generation;
  const t = await api("/api/record/" + id + "/time", { action: "pause" });
  if (g === generation) renderTimer(t);
}
async function navigate(id) {
  await save();
  await pause();
  await load(id);
  await refresh();
}
$("previous").onclick = () =>
  action(async () => {
    const i = queue.findIndex((r) => r.record_id === current.record.record_id);
    if (i > 0) await navigate(queue[i - 1].record_id);
  });
$("next").onclick = () =>
  action(async () => {
    const i = queue.findIndex((r) => r.record_id === current.record.record_id);
    if (i < 19) await navigate(queue[i + 1].record_id);
  });
$("queue").onchange = (e) => {
  const id = e.target.value;
  action(() => navigate(id));
};
$("reload").onclick = () =>
  action(async () => {
    if (
      !dirty ||
      window.confirm(
        "Discard unsaved form changes and reload the saved record?",
      )
    )
      await load(current.record.record_id);
  });
$("save").onclick = () =>
  action(async () => {
    await save();
    await refresh();
  });
$("copy-source").onclick = () => {
  if (!current || busy) return;
  const s = current.record.pilot_row.source_record;
  form.elements.namedItem("verified_formula").value =
    typeof s.Composition === "string"
      ? s.Composition
      : current.record.pilot_row.identity?.identity_formula || "";
  form.elements.namedItem("verified_value").value = Array.isArray(s.Value)
    ? s.Value.length === 1
      ? s.Value[0]
      : ""
    : (s.Value ?? "");
  form.elements.namedItem("verified_units").value = s.Unit || s.Raw_unit || "";
  dirty = true;
  $("attest").checked = false;
  $("save-status").textContent =
    "Extracted fields copied provisionally. Verify each against the original experiment; criteria and original measurement DOI/date were not answered.";
};
$("configure").onclick = () =>
  action(async () => {
    if (!$("cutoff-ack").checked)
      throw new Error("Researcher cutoff acknowledgement is required.");
    await api("/api/settings", {
      cutoff: $("cutoff").value,
      reviewer: $("setup-reviewer").value,
      attestation: true,
    });
    $("cutoff-ack").checked = false;
    await refresh();
  });
$("submit").onclick = () =>
  action(async () => {
    if (!$("attest").checked)
      throw new Error(
        "Explicit record-specific human attestation is required.",
      );
    const id = current.record.record_id,
      g = generation;
    const value = await api("/api/record/" + id + "/submit", {
      expected_version: current.review.version,
      data: data(),
      attestation: true,
    });
    if (g !== generation) return;
    render(value);
    $("save-status").textContent =
      "Your explicit adjudication was saved with its audit event. Review the evidence again before changing it.";
    await refresh();
  });
$("time-start").onclick = () =>
  action(async () =>
    renderTimer(
      await api("/api/record/" + current.record.record_id + "/time", {
        action: "start",
      }),
    ),
  );
$("time-pause").onclick = () =>
  action(async () => {
    await save();
    await pause();
    await refresh();
  });
$("time-report").onclick = () =>
  action(async () => {
    const seconds = Number($("offtool-minutes").value) * 60;
    renderTimer(
      await api("/api/record/" + current.record.record_id + "/time", {
        action: "report",
        seconds,
        reason: $("offtool-reason").value,
        reviewer: form.elements.namedItem("reviewer").value,
      }),
    );
    $("offtool-minutes").value = "";
    $("offtool-reason").value = "";
    await refresh();
  });
$("article").onclick = () =>
  action(async () => {
    const id = current.record.source.cached_article_id,
      g = generation;
    const response = await fetch("/api/article/" + id, {
      credentials: "same-origin",
      headers: { "X-Curation-Token": token },
    });
    if (!response.ok)
      throw new Error(
        "Licensed local text is unavailable; source remains unresolved.",
      );
    const text = await response.text();
    if (g === generation) {
      $("article-text").textContent = text;
      $("article-text").hidden = false;
    }
  });
$("show-summary").onclick = () => action(refresh);
$("export-local").onclick = () =>
  action(async () => {
    const result = await api("/api/export-local", {});
    $("save-status").textContent =
      "Private ignored export: " +
      result.file +
      " · SHA256 " +
      result.sha256 +
      ". No source records published.";
  });
setInterval(async () => {
  if (!current?.timer.active || document.hidden || busy) return;
  const id = current.record.record_id,
    g = generation;
  try {
    const t = await api("/api/record/" + id + "/time", { action: "heartbeat" });
    if (g === generation) renderTimer(t);
  } catch (e) {
    problem(e);
  }
}, 10000);
document.addEventListener("visibilitychange", () => {
  if (document.hidden && current?.timer.active) {
    const id = current.record.record_id,
      g = generation;
    api("/api/record/" + id + "/time", { action: "pause" }, { keepalive: true })
      .then((t) => {
        if (g === generation) renderTimer(t);
      })
      .catch(problem);
  }
});
window.addEventListener("beforeunload", (e) => {
  if (dirty) {
    e.preventDefault();
    e.returnValue = "";
  }
});
action(async () => {
  await refresh();
  await load(queue[0].record_id);
});
