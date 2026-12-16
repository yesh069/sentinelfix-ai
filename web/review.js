function inference(d) {
  if (!d.inference?.length) return "";
  return (
    "<h3>Groq execution</h3>" +
    d.inference
      .map(
        (r) =>
          `<details><summary>${r.stage} · ${r.model} · ${r.ms} ms</summary><p>${r.status} · ${r.attempts} attempt(s) · ${r.prompt_tokens ?? "—"} input / ${r.completion_tokens ?? "—"} output tokens</p><pre>${escapeText(JSON.stringify(r.result ?? "Deterministic fallback", null, 2))}</pre></details>`,
      )
      .join("")
  );
}
function checks(d) {
  if (!d.comparison) return "";
  return (
    "<h3>Check changes</h3>" +
    Object.entries(d.comparison)
      .map(
        ([name, v]) =>
          `<div class="row event"><b>${escapeText(name)}</b><span>${v.baseline ? "Passed" : "Failed"} → ${v.patched ? "Passed" : "Failed"}</span></div>`,
      )
      .join("")
  );
}
function supplement(d) {
  const p = d.patch;
  const similar = data.items
    .filter((x) => x.id !== d.id && x.log === d.log)
    .slice(0, 4);
  if (tab === 0)
    return (
      inference(d) +
      (similar.length
        ? "<h3>Matching incidents</h3>" +
          similar
            .map(
              (x) =>
                `<button data-id="${x.id}">INC-${x.id} · ${state(x)}</button>`,
            )
            .join(" ")
        : "")
    );
  if (tab === 1 && p)
    return `<div class="split"><section><h3>Before</h3><pre>${escapeText(p.before)}</pre></section><section><h3>After</h3><pre>${escapeText(p.after)}</pre></section></div>${inference(d)}`;
  if (tab === 2)
    return (
      (d.hosted_url
        ? `<p><a href="${encodeURI(d.hosted_url)}" target="_blank" rel="noopener">Open hosted job ↗</a></p>`
        : "") + checks(d)
    );
  if (!tour && (tab === 3 || tab === 4))
    return '<button id="verify">Check review and audit status</button><p id="verification" role="status"></p>';
  return "";
}
function actions(d) {
  if (tour || d.busy) return "";
  if (d.state === "detected" && d.key)
    return '<button data-action="autofix">Run through validation</button>';
  if (
    d.patch &&
    !d.pr &&
    ["awaiting_approval", "patch_proposed", "validation_failed"].includes(
      d.state,
    )
  )
    return '<button data-action="reject">Reject patch</button>';
  if (d.state === "merged" && demo())
    return `<button data-repeat="${d.key}">Repeat demo</button>`;
  return "";
}
function analytics() {
  const rows = data.items,
    closed = rows.filter((x) => x.state === "merged");
  const seconds = closed.map(
    (d) => (Date.parse(d.audit.at(-1).time) - Date.parse(d.created)) / 1000,
  );
  const days = Array.from({ length: 7 }, (_, i) =>
    new Date(
      (tour
        ? Math.max(...rows.map((x) => Date.parse(x.created)))
        : Date.now()) -
        (6 - i) * 86400000,
    )
      .toISOString()
      .slice(0, 10),
  );
  const trend = days.map(
    (day) => rows.filter((x) => x.created.startsWith(day)).length,
  );
  show(
    `<h2>Incident trends</h2><p>${rows.length} loaded · ${closed.length} resolved · ${tour ? "recorded" : demo() ? "simulated" : "connected"}</p><h3>Mean resolution time</h3><b>${seconds.length ? Math.round(seconds.reduce((a, b) => a + b, 0) / seconds.length) + " seconds" : "No completed incidents"}</b><h3>New incidents · UTC</h3>${days.map((day, i) => `<div class="row event">${day}<meter aria-label="${day}" max="${Math.max(1, ...trend)}" value="${trend[i]}"></meter>${trend[i]}</div>`).join("")}`,
  );
}
function printReport(d) {
  const out = $("#printout");
  out.innerHTML = `<h1>SentinelFix · INC-${d.id}</h1><h2>${d.title}</h2><p>${d.target} · ${state(d)} · ${d.severity}</p><pre>${escapeText(d.log)}</pre><p>${escapeText(d.analysis?.reason ?? "Pending investigation")}</p><p>${escapeText(d.risk || "Pending validation")}</p>${checks(d)}<pre>${escapeText(d.patch?.diff ?? "")}</pre>${inference(d)}<p>${escapeText(d.pr?.url ?? d.pr?.label ?? "No pull request")}</p><h3>Audit trail</h3>${events([d])}`;
  out.querySelectorAll("details").forEach((el) => (el.open = true));
  window.print();
}
function custom(file = {}) {
  show(`<h2>Analyze a Python function</h2><p>Use authorized, non-sensitive code. One function with a ratio, average or first/last lookup. Files must match the two-line format. Hosted validation sends this module and plan to the configured GitHub workflow.</p>
 <label>Module path<input id="path" value="rates.py"></label>
 <label>Source<textarea id="source" rows="4">def success_rate(done, total):
    return done / total</textarea></label>
 <label>Traceback<textarea id="trace">ZeroDivisionError rates.py:2</textarea></label>
 <label><input type="checkbox" id="contract"> Return zero for an empty input or zero divisor</label>
 <button class="primary" id="analyze">Create incident</button>`);
  if (file.path) {
    $("#path").value = file.path;
    $("#source").value = file.source;
    $("#trace").value = file.log;
  }
}
async function extra(b) {
  const x = b.dataset;
  const d = data?.items.find((row) => row.id === selected);
  if (b.id === "theme") {
    document.body.classList.toggle("night");
    localStorage.theme = document.body.classList.contains("night")
      ? "night"
      : "day";
  }
  if (b.id === "trends") analytics();
  if (b.id === "pdf") printReport(d);
  if (b.id === "custom") custom();
  if (b.id === "verify") {
    const v = await api("/" + selected + "/status");
    $("#verification").textContent =
      "Audit " +
      v.audit +
      " · " +
      v.remote.state +
      (v.remote.checks
        ? " · " +
          v.remote.checks +
          " · revision " +
          (v.remote.current && v.remote.base_unchanged ? "matches" : "changed")
        : "");
  }
  if (b.id === "files") {
    show("<h2>Repository</h2><p>Reading permitted modules…</p>");
    const index = await api("/api/workspace");
    show(
      `<h2>Repository</h2><p>${data.target} · ${index.branch} · ${index.protected ? "protected" : "no protected branch detected"}</p><p>Only supported standalone modules can be opened.</p>` +
        index.files
          .map(
            (path) =>
              `<button class="item" data-file="${path}">${path}</button>`,
          )
          .join(""),
    );
  }
  if (x.file) {
    const file = await api("/api/workspace?path=" + encodeURIComponent(x.file));
    if (file.case)
      show(
        `<h2>${file.path}</h2><pre>${escapeText(file.source)}</pre><button data-repeat="${file.case}">Create incident</button>`,
      );
    else custom(file);
  }
  if (x.repeat || b.id === "analyze") {
    loading = true;
    const body = x.repeat
      ? x.repeat === "custom"
        ? {
            path: d.function.path,
            source: d.function.before,
            log: d.log,
            zero_on_boundary: true,
          }
        : { case: x.repeat }
      : {
          path: $("#path").value,
          source: $("#source").value,
          log: $("#trace").value,
          zero_on_boundary: $("#contract").checked,
        };
    const row = await api("", body);
    selected = row.id;
    $("#search").value = "";
    $("#filter").selectedIndex = 0;
    await refresh(true);
    modal.close();
  }
}
if (localStorage.theme === "night") document.body.classList.add("night");
