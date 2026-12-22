const $ = (id) => document.getElementById(id),
  pretty = (x) => JSON.stringify(x, null, 2),
  words = (x) => x.replace(/[-.]/g, " ").replace(/^./, (m) => m.toUpperCase());
let model,
  tab = 0,
  current,
  epoch = 0;
const safe = (el, text) => {
  el.textContent = text;
  return el;
};
function detail(id) {
  const op = model.operations[id];
  if (tab === 1)
    return [
      model.flows[id].title,
      "Workflow",
      model.flows[id].steps.length + " steps",
    ];
  if (tab === 2) return [id, "Webhook", "HMAC"];
  const keys = id.replace(/^v1\./, "").split(".");
  return [model.titles[id], keys[0] === "oauth" ? "OAuth" : words(keys[0]), op.method];
}
function render() {
  const ids = [
    Object.keys(model.operations),
    model.flows.map((_, i) => i),
    model.events,
  ][tab];
  const list = $("list");
  list.replaceChildren();
  let group = "";
  for (const id of ids) {
    const [name, category, tag] = detail(id);
    if (
      ![name, category, id, tag, model.operations[id]?.path]
        .join(" ")
        .toLowerCase()
        .includes($("filter").value.toLowerCase().trim())
    )
      continue;
    if (category !== group) {
      list.append(safe(document.createElement("h3"), category));
      group = category;
    }
    const b = document.createElement("button");
    b.append(
      safe(document.createElement("i"), tag),
      document.createTextNode(name),
    );
    b.classList.toggle("active", id === current);
    b.onclick = () => choose(id);
    list.append(b);
  }
  if (!list.children.length) safe(list, "No matches");
}
function choose(id) {
  epoch++;
  current = id;
  const [name, category, tag] = detail(id),
    op = model.operations[id];
  const reference = tab === 1 ? model.flows[id].id : tab === 2 ? "event." + id : id;
  $("reference").href = "/docs#" + reference;
  safe($("group"), category);
  safe($("title"), name);
  safe(
    $("route"),
    tab === 0
      ? tag + "   " + op.path
      : tab === 1
        ? tag + " · Isolated scenario"
        : "Signed delivery · " + id,
  );
  safe(
    $("scope"),
    tab === 0
      ? [op.access, op.scope].filter(Boolean).join("   /   ")
      : tab === 1
        ? "Checks run in sequence with shared state"
        : "Tests valid, altered and expired signatures",
  );
  $("account").hidden = tab !== 0 || ["app", "public"].includes(op?.access);
  $("account").value = "";
  $("input").hidden = $("reset").hidden = tab !== 0;
  $("input").value = pretty(model.cases[id] || {});
  $("steps").hidden = !tab;
  $("steps").replaceChildren();
  if (tab)
    for (const item of tab === 1
      ? model.flows[id].steps.map((s) => s.id || "Patient selects pharmacy")
      : [
          "Verify original payload",
          "Reject changed bytes",
          "Reject stale timestamp",
        ])
      $("steps").append(safe(document.createElement("p"), item));
  safe($("label"), ["Request", "Steps", "Assertions"][tab]);
  safe($("run"), ["Send request", "Run workflow", "Verify event"][tab]);
  safe($("output"), "Run a check to see the response.");
  safe($("status"), "Ready");
  render();
}
async function post(data) {
  const res = await fetch("/run", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  const result = await res.json();
  if (!res.ok) throw Error(result.error || "Check failed");
  return result;
}
function notice(text, bad = false) {
  $("notice").hidden = false;
  $("notice").classList.toggle("bad", bad);
  safe($("notice"), text);
}
async function run(all) {
  const token = ++epoch;
  const button = $(all ? "all" : "run");
  button.disabled = true;
  try {
    if (all) {
      notice("Running all checks…");
      const results = await post({ suite: true });
      notice(
        results.length +
          " checks passed · " +
          results.filter((x) => x.status).length +
          " HTTP cases · " +
          results.filter((x) => x.steps).length +
          " workflows · " +
          results.filter((x) => x.event).length +
          " events",
      );
      return;
    }
    safe($("status"), "Running…");
    const data = await post(
      tab === 1
        ? { flow: current }
        : tab === 2
          ? { event: current }
          : {
              id: current,
              input: JSON.parse($("input").value),
              account: $("account").value,
            },
    );
    if (token !== epoch) return;
    safe($("output"), pretty(data.body ?? data));
    $("output").scrollTop = 0;
    safe($("status"), tab ? "Passed" : "HTTP " + data.status);
  } catch (e) {
    if (all) notice(e.message, true);
    else {
      safe($("status"), "Error");
      safe($("output"), e.message);
    }
  } finally {
    button.disabled = false;
  }
}
async function init() {
  model = await (await fetch("/manifest")).json();
  safe($("sdk"), "●  Offline  /  " + model.sdk);
  if (model.connected) {
    safe($("connect"), "Disconnect");
    $("connect").onclick = async (e) => {
      e.preventDefault();
      await post({ disconnect: true });
      location.assign("/");
    };
    notice("Fixture Clinic connected · Signed auth test passed");
  }
  if (location.search.includes("denied"))
    notice("Access denied · No credentials issued", true);
  const buttons = document.querySelectorAll("nav button");
  buttons.forEach(
    (b, i) =>
      (b.onclick = () => {
        tab = i;
        buttons.forEach((x) => x.classList.toggle("active", b === x));
        $("filter").value = "";
        $("filter").placeholder = [
          "Search 73 operations",
          "Search workflows",
          "Search events",
        ][tab];
        choose(["v1.auth.test", 0, model.events[0]][tab]);
        $("list").scrollTop = 0;
      }),
  );
  $("filter").oninput = render;
  $("run").onclick = () => run(false);
  $("all").onclick = () => run(true);
  $("reset").onclick = () => choose(current);
  buttons[0].click();
}
init();
