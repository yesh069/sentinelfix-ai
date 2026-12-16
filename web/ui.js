const $ = (s) => document.querySelector(s),
  modal = $("dialog");
let data,
  selected,
  tab = 0,
  key = "",
  timer,
  loading = false;
const escapeText = (s) =>
  String(s)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
const date = (s) =>
  new Date(s).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
const badge = (d) => `<span class="badge ${d.severity}">${d.severity}</span>`;
const state = (d) => d.state.replaceAll("_", " ");
const demo = () => data.target === "Local simulation";
const stage = (d) =>
  d.state === "merged"
    ? 4
    : d.pr
      ? 3
      : d.runs || d.busy === "validate"
        ? 2
        : d.patch
          ? 1
          : 0;
function error(e) {
  if (modal.open) {
    let message =
      modal.querySelector("[role=alert]") || document.createElement("p");
    message.role = "alert";
    message.textContent = e.message;
    $("#content").append(message);
    return;
  }
  $("#error").textContent = e.message;
  setTimeout(() => ($("#error").textContent = ""), 6000);
}
let tour = false;
async function openTour() {
  const names = [
    "judges-review",
    "live-review",
    "sample-report",
    "hosted-function",
  ];
  const entries = await Promise.all(
    names.map(async (name) => {
      const r = await fetch("/tour/" + name + ".json");
      if (!r.ok) throw Error("Tour unavailable");
      return r.json();
    }),
  );
  tour = true;
  $("#add").textContent = "Explore guide (PDF)";
  $("#add").onclick = () => window.open("/guide.pdf", "_blank", "noopener");
  $("#files").onclick = () =>
    window.open(
      "https://github.com/yesh069/sentinelfix-ai",
      "_blank",
      "noopener",
    );
  $("#settings").textContent = "Operator sign in";
  $("#settings").onclick = () => location.assign("/?operator");
  return {
    target: "Public tour",
    ai: "Recorded",
    items: entries.map((report, i) => ({ ...report, id: 101 + i, report })),
  };
}
async function api(path = "", body) {
  if (tour) {
    if (!path && !body) return data;
    if (path === "/" + selected + "/report" && !body)
      return data.items.find((d) => d.id === selected).report;
    throw Error("Public tour is read-only");
  }
  const r = await fetch(
    path.startsWith("/api/") ? path : "/api/incidents" + path,
    {
      method: body ? "POST" : "GET",
      headers: {
        "X-Console": "1",
        "X-Approve": path.endsWith("/approve") ? String(selected) : "",
        "Content-Type": "application/json",
        Authorization: "Bearer " + key,
      },
      body: body && JSON.stringify(body),
    },
  );
  if (r.status === 401) {
    if (
      !path &&
      !body &&
      !key &&
      !new URLSearchParams(location.search).has("operator")
    ) {
      try {
        return await openTour();
      } catch (err) {
        if (tour) throw err;
      }
    }
    key = await new Promise((resolve) => {
      show(
        '<h2>Console access</h2><a href="/">Return to public tour</a><form id="login"><label>Operator key<input type="password" autocomplete="off" required></label><button type="submit" class="primary">Sign in</button></form>',
      );
      const input = $("#login input");
      input.focus();
      modal.addEventListener(
        "close",
        () => {
          const value = input.value;
          input.value = "";
          resolve(value);
        },
        { once: true },
      );
      $("#login").onsubmit = (e) => {
        e.preventDefault();
        modal.close();
      };
    });
    if (key) return api(path, body);
  }
  const j = await r.json();
  if (!r.ok)
    throw Error(typeof j.detail === "string" ? j.detail : "Request rejected");
  return j;
}
async function refresh(follow = false) {
  clearTimeout(timer);
  try {
    data = await api();
    const rows = data.items;
    selected ??= rows[0]?.id;
    const d = rows.find((x) => x.id === selected);
    if (follow && d) tab = Math.min(3, stage(d));
    $("#mode").textContent = tour
      ? "Public tour"
      : demo()
        ? "● Local demo"
        : "● GitHub";
    $("#sub").textContent = tour
      ? "Four recorded cases | Read-only | Select a count to filter"
      : data.target + "  /  " + data.ai + " investigation";
    const open = rows.filter((x) => x.state !== "merged");
    $("#metrics").innerHTML = [
      ["◎", "Open incidents", open.length],
      ["⚠", "Critical", rows.filter((x) => x.severity === "Critical").length],
      [
        "◷",
        "Awaiting approval",
        open.filter((x) => x.state === "awaiting_approval").length,
      ],
      [
        "✓",
        tour ? "Merged records" : demo() ? "Simulated merges" : "Merged",
        rows.length - open.length,
      ],
    ]
      .map(
        ([icon, label, n], i) =>
          `<button data-filter="${["Open", "Critical", "Awaiting approval", "Merged"][i]}"><i>${icon}</i><span>${label}</span><b>${n}</b></button>`,
      )
      .join("");
    inbox();
    if (rows.some((x) => x.busy))
      timer = setTimeout(() => refresh(d?.busy != null), 1100);
  } catch (e) {
    error(e);
    if (!e.message.includes("key")) timer = setTimeout(() => refresh(), 5000);
  }
}
function inbox() {
  const f = $("#filter").value,
    q = $("#search").value.toLowerCase();
  if (!data) return;
  const matches = data.items.filter(
    (d) =>
      (f === "All incidents" ||
        f === d.severity ||
        (f === "Awaiting approval" && d.state === "awaiting_approval") ||
        (f === "Merged" && d.state === "merged") ||
        (f === "Open" && d.state !== "merged")) &&
      ("inc-" + d.id + d.title + d.key + d.cwe).toLowerCase().includes(q),
  );
  for (const b of document.querySelectorAll("[data-filter]"))
    b.setAttribute("aria-pressed", String(b.dataset.filter === f));
  if (!matches.some((d) => d.id === selected)) {
    selected = matches[0]?.id;
    tab = 0;
  }
  if (matches.length || !data.items.length)
    detail(matches.find((d) => d.id === selected));
  else
    $("#detail").innerHTML =
      '<p class="pad">No matching incidents. Clear the search or select All incidents.</p>';
  $("#list").innerHTML =
    matches
      .map(
        (d) =>
          `<button class="item ${d.id === selected ? "active" : ""}" data-id="${d.id}"><div class="row"><span>INC-${d.id} · ${d.key || "unknown"}</span>${badge(d)}</div><b>${d.title}</b><div class="row"><span>● ${state(d)}${tour ? " / " + (d.pr?.label || "No PR") : ""}</span><time>${date(d.created)}</time></div></button>`,
      )
      .join("") || '<p class="pad">No matching incidents.</p>';
}
const events = (rows) =>
  rows
    .flatMap((d) => d.audit.map((a) => ({ ...a, id: d.id })))
    .sort((a, b) => b.time.localeCompare(a.time))
    .map(
      (a) =>
        `<div class="event">INC-${a.id} · ${a.event}<br><time>${date(a.time)} · ${a.state}</time></div>`,
    )
    .join("");
function detail(d) {
  if (!d) {
    $("#detail").innerHTML =
      '<p class="pad">Create an incident to begin. <a href="/">Explore recorded cases</a></p>';
    return;
  }
  const a = d.analysis,
    p = d.patch,
    r = d.runs,
    pr = d.pr;
  const [action, label] = tour
    ? []
    : {
        detected: ["investigate", "Investigate"],
        failed: ["investigate", "Retry investigation"],
        investigating: ["patch", "Generate patch"],
        patch_proposed: ["validate", "Validate · " + data.validator],
        validation_failed: ["validate", "Retry validation"],
        awaiting_approval: pr
          ? ["approve", "Approve patch"]
          : ["pr", demo() ? "Create simulated PR" : "Create GitHub PR"],
        approved: ["merge", demo() ? "Simulate merge" : "Merge on GitHub"],
      }[d.state] || [];
  let body = "";
  if (tab === 0)
    body =
      `<h3>Incident evidence</h3><p>${d.origin} · ${date(d.created)}</p><pre>${d.log}</pre>` +
      (a
        ? `<h3>Root cause · ${d.cwe || d.category}</h3><p>${a.reason}</p><pre>${a.path}:${a.line}  ${escapeText(a.source)}</pre><p>Confidence · ${a.confidence}</p><details><summary>Explore ${a.path}</summary><pre>${escapeText(a.before || a.source)}</pre></details>${d.advice ? "<h3>Model suggestion · unverified</h3><p>" + escapeText(d.advice) + "</p>" : ""}`
        : "<h3>Source correlation pending</h3><p>Investigate this event to locate the affected Python function and review the evidence before generating a fix.</p>");
  if (tab === 1 && p)
    body = `<h3>${d.branch} · proposed</h3><p>${p.reason}</p><pre>${p.diff
      .split("\n")
      .map(
        (l) =>
          '<span class="' +
          (l.startsWith("+") ? "plus" : l.startsWith("-") ? "minus" : "") +
          '">' +
          escapeText(l) +
          "</span>",
      )
      .join("")}</pre>`;
  if (tab === 2 && r)
    body =
      ["before", "after"]
        .map(
          (s) =>
            "<h3>" +
            (s === "before" ? "Baseline" : "Patched") +
            "</h3>" +
            Object.entries(r[s])
              .map(
                ([k, v]) =>
                  `<details><summary>${k} · <span class="badge ${v.ok ? "ok" : "Critical"}">${v.ok ? "Passed" : "Failed"}</span></summary><pre>${escapeText(v.command + "\n" + v.output)}</pre></details>`,
              )
              .join(""),
        )
        .join("") +
      "<h3>Residual risk</h3><p>" +
      d.risk +
      "</p>";
  if (tab === 3 && tour && !pr)
    body =
      "<p>This run stopped after validation. No pull request was created.</p>";
  if (tab === 3 && pr)
    body = `<h3>${pr.url ? '<a href="' + encodeURI(pr.url) + '" target="_blank" rel="noopener">' + pr.label + "</a>" : pr.label}</h3><p>${d.branch} → ${pr.base_ref || "main"}</p><h3>${d.approval ? "Approved by " + d.approval.actor : "Human approval required"}</h3><p>${d.risk} ${demo() ? "This simulation changes no remote files." : ""}</p>`;
  if (tab === 4) body = events([d]);
  if (tab === 0 && a) body += `<h3>Investigation activity</h3>${events([d])}`;
  body = supplement(d) + body;
  $("#detail").innerHTML =
    `<div class="pad"><div class="row"><span>INC-${d.id} &nbsp; / &nbsp; ${d.category} &nbsp; ${badge(d)}</span><small>${state(d)}</small></div><h2>${d.title}</h2><span>${d.key || "unknown"} · Python · ${d.target}</span><div class="steps">${["Detect", "Patch", "Validate", "Review", "Merge"].map((s, i) => '<div class="' + (i <= stage(d) ? "done" : "") + '">' + s + "</div>").join("")}</div></div><div class="tabs">${["Investigation", "Patch", "Validation", "Pull request", "Audit"].map((s, i) => '<button data-tab="' + i + '" class="' + (tab === i ? "active" : "") + '">' + s + "</button>").join("")}</div><div class="body">${d.error ? '<p class="badge Critical">' + d.error + "</p>" : ""}${body || "<h3>" + (d.busy ? "Working…" : "No results yet") + "</h3><p>Complete the current step to continue.</p>"}</div><footer class="row"><div class="tools"><button id="report">↓ JSON</button><button id="pdf">Print / PDF</button>${actions(d)}</div>${d.busy ? "<button disabled>" + d.busy + " in progress…</button>" : action ? '<button class="primary" data-action="' + action + '">' + label + " →</button>" : d.state !== "merged" ? "<small>Review required</small>" : '<small class="ok">✓ ' + (demo() ? "Simulated merge complete" : "Merged") + "</small>"}</footer>`;
}
function show(html) {
  $("#content").innerHTML = html;
  if (!modal.open) modal.showModal();
}
$("#add").onclick = () =>
  show(
    '<h2>New incident</h2><button id="custom" class="primary">Analyze a Python function</button><h3>Run a synthetic scenario</h3>' +
      Object.entries(data.scenarios)
        .map(
          ([k, v]) =>
            '<button class="item" data-case="' + k + '">' + v + " →</button>",
        )
        .join("") +
      '<h3>Import synthetic evidence</h3><p>Only the matched scenario is retained.</p><input type="file" aria-label="Synthetic log file" id="file"><textarea aria-label="Log text" id="log" maxlength="32000" placeholder="Paste log, trace or scanner text"></textarea><button id="import" class="primary">Import incident</button>',
  );
$("#activity").onclick = () =>
  show("<h2>Recent activity</h2>" + events(data.items));
$("#settings").onclick = () =>
  show(
    "<h2>Settings</h2><h3>Repository</h3>" +
      data.target +
      "<h3>Investigation</h3>" +
      data.ai +
      " · constrained Python repairs<h3>Validation</h3>" +
      data.validator +
      " · pytest · Bandit · detect-secrets · AST checks. CVE feed unavailable in sandbox.<p>Use Repository to browse permitted modules. Set GITHUB_REPO and credentials on the server to change targets.</p><button id=connection>Check connection</button><p id=health role=status></p>",
  );
$("#home").onclick = () => {
  modal.close();
  $("#search").value = "";
  $("#filter").selectedIndex = 0;
  inbox();
};
$("#metrics").onclick = (e) => {
  const button = e.target.closest("[data-filter]");
  if (!button || loading) return;
  $("#search").value = "";
  const f = $("#filter");
  f.value =
    f.value === button.dataset.filter ? "All incidents" : button.dataset.filter;
  inbox();
};
$("#search").oninput = $("#filter").onchange = inbox;
document.onclick = async (e) => {
  const b = e.target.closest("button");
  if (!b || loading) return;
  const x = b.dataset;
  try {
    if (tour && ["files", "settings", "add"].includes(b.id)) return;
    await extra(b);
    if (b.id === "connection") {
      const r = await api("/api/ready");
      const index = await api("/api/workspace");
      $("#health").textContent =
        (r.ready ? "Validator ready" : "Unavailable") +
        " · " +
        index.files.length +
        " module paths";
    }
    if (x.id) {
      selected = +x.id;
      tab = tour
        ? 0
        : Math.min(3, stage(data.items.find((d) => d.id === selected)));
      await refresh();
      if (innerWidth < 850) $("#detail").scrollIntoView();
    }
    if (x.tab) {
      tab = +x.tab;
      detail(data.items.find((d) => d.id === selected));
    }
    if (x.case || b.id === "import") {
      loading = true;
      const file = $("#file").files[0];
      if (!x.case && file?.size > 32000) throw Error("File exceeds 32 KB");
      const d = await api(
        "",
        x.case
          ? { case: x.case }
          : { log: file ? await file.text() : $("#log").value },
      );
      selected = d.id;
      $("#search").value = "";
      $("#filter").selectedIndex = 0;
      await refresh(true);
      modal.close();
    }
    if (x.action) {
      if (
        (["approve", "merge", "pr", "reject"].includes(x.action) ||
          (data.validator === "GitHub Actions" &&
            ["validate", "autofix"].includes(x.action))) &&
        !confirm(
          b.textContent + " INC-" + selected + " on " + data.target + "?",
        )
      )
        return;
      loading = true;
      b.disabled = true;
      await api("/" + selected + "/" + x.action, {});
      await refresh(true);
    }
    if (b.id === "report") {
      const d = await api("/" + selected + "/report"),
        link = document.createElement("a");
      link.href = URL.createObjectURL(
        new Blob([JSON.stringify(d, null, 2)], { type: "application/json" }),
      );
      link.download = "INC-" + selected + ".json";
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    }
  } catch (e) {
    error(e);
    b.disabled = false;
  } finally {
    loading = false;
  }
};
refresh();
