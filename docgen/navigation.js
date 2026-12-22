const pages = Array.from(document.querySelectorAll("article"));
const nav = document.querySelector("aside");
const links = Array.from(document.querySelectorAll("nav a"));
const search = document.querySelector("input");
const menu = document.querySelector("#menu");
const lang = document.querySelector("select");
function toggle(expanded) {
  nav.classList.toggle("visible", expanded);
  menu.setAttribute("aria-expanded", String(expanded));
}
function highlight(page) {
  if (page.dataset.ready) return;
  page.dataset.ready = "true";
  if (page.querySelector(".signature")) {
    const button = document.createElement("button");
    button.className = "jump";
    button.textContent = "Jump to example and response ↓";
    const examples = page.querySelector(".examples");
    button.onclick = () => {
      examples.scrollIntoView();
      examples.querySelector("button").focus({ preventScroll: true });
    };
    page.querySelector(".signature").after(button);
  }
  const patterns =
    /(?<comment>^\s*(?:#|\/\/).*)|(?<string>"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')|(?<kw>\b(?:import|from|new|return|if|else|await|const|var|function|func|public|private|class|true|false|null|None|using|require|try|catch|except|def|end)\b)|(?<func>[a-zA-Z_]\w*(?=\())|(?<num>\b\d+\b)/gm;
  for (const pre of page.querySelectorAll("figure pre")) {
    const src = pre.textContent;
    const nodes = [];
    let start = 0;
    for (const match of src.matchAll(patterns)) {
      const token = document.createElement("span");
      token.className = Object.keys(match.groups).find(
        (k) => match.groups[k] !== undefined,
      );
      token.textContent = match[0];
      nodes.push(src.slice(start, match.index), token);
      start = match.index + match[0].length;
    }
    pre.replaceChildren(...nodes, src.slice(start));
  }
}
function filter() {
  const query = search.value.trim().toLowerCase().split(/\s+/);
  for (const link of links) {
    const haystack = (
      link.textContent +
      " " +
      link.hash +
      " " +
      link.dataset.path
    ).toLowerCase();
    link.hidden = !query.every((word) => haystack.includes(word));
  }
  for (const group of nav.querySelectorAll("section")) {
    const details = group.querySelector("details");
    if (details)
      details.open = Boolean(
        search.value.trim() || group.querySelector("[aria-current]"),
      );
    group.hidden = !group.querySelector("a:not([hidden])");
  }
  document.querySelector("#empty").hidden = links.some((link) => !link.hidden);
}
function showPage() {
  const selected =
    document.getElementById(location.hash.slice(1))?.closest("article") ||
    pages[0];
  const alias = selected.querySelector(".signature code")?.id;
  if (alias && location.hash !== "#" + alias) {
    history.replaceState(null, "", "#" + alias);
  }
  for (const page of pages) page.hidden = page !== selected;
  selected.classList.add("active");
  highlight(selected);
  const section =
    selected.id.startsWith("event.") || selected.id.startsWith("webhooks.")
      ? 3
      : selected.id === "workflows" || selected.id.startsWith("flow.")
        ? 1
        : selected.id === "methods" ||
            selected.querySelector(".signature,.route") ||
            selected.id.startsWith("model.")
          ? 2
          : 0;
  document
    .querySelectorAll(".sections a")
    .forEach((a, i) => a.classList.toggle("active", i === section));
  for (const link of links) {
    if (link.hash === "#" + (alias || selected.id)) {
      link.setAttribute("aria-current", "page");
      const parent = link.closest("details");
      if (parent) parent.open = true;
      if (!link.hidden) link.scrollIntoView({ block: "nearest" });
    } else link.removeAttribute("aria-current");
  }
  document.title =
    selected.querySelector("h1").textContent +
    " · " +
    document.querySelector("header").dataset.title;
  toggle(false);
  window.scrollTo(0, 0);
}
menu.onclick = () => toggle(!nav.classList.contains("visible"));
search.oninput = filter;
search.onkeydown = (e) => {
  if (e.key === "Enter") nav.querySelector("a:not([hidden])")?.click();
};
nav.onclick = (e) => {
  if (e.target.closest("a")) {
    toggle(false);
    search.value = "";
    filter();
  }
};
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") {
    search.value = "";
    filter();
    toggle(false);
    search.blur();
  }
  if (
    e.key === "/" &&
    document.activeElement !== search &&
    !e.ctrlKey &&
    !e.metaKey
  ) {
    e.preventDefault();
    toggle(true);
    search.focus();
  }
});
if (lang)
  lang.onchange = () => {
    const current = pages.find((page) => !page.hidden);
    location.assign(lang.value + "#" + current.id);
  };
document.addEventListener("click", async (e) => {
  const button = e.target.closest("figure button");
  if (!button) return;
  const code = button.closest("figure").querySelector("pre");
  try {
    await navigator.clipboard.writeText(code.textContent);
    button.textContent = "Copied";
  } catch {
    const range = document.createRange();
    range.selectNodeContents(code);
    const selection = getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    button.textContent = "Selected";
  }
  setTimeout(() => (button.textContent = "Copy"), 1500);
});
window.addEventListener("hashchange", showPage);
showPage();
