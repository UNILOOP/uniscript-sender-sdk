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
    group.hidden = !group.querySelector("a:not([hidden])");
  }
  document.querySelector("#empty").hidden = links.some((link) => !link.hidden);
}
function showPage() {
  const selected = pages.find((p) => "#" + p.id === location.hash) || pages[0];
  for (const page of pages) page.hidden = page !== selected;
  for (const link of links) {
    if (link.hash === "#" + selected.id) {
      link.setAttribute("aria-current", "page");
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
  if (e.target.closest("a")) toggle(false);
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
if (lang) lang.onchange = () => location.assign(lang.value + location.hash);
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
