// badge-shelf editor. Plain JS, no build step, no inline code (strict CSP).
// User text only ever reaches the DOM through textContent/value, never innerHTML.
"use strict";

const TOKEN = document.querySelector('meta[name="badge-shelf-token"]').content;
const $ = (id) => document.getElementById(id);

const state = {
  cfg: null,
  themes: [],
  dirty: false,
  open: new Set(),        // badge ids with the details row open
  svgs: {},               // id -> svg text from the last preview
  banner: null,
  urls: new Map(),        // svg text -> blob URL
  drag: null,             // {gi, bi}
  previewTimer: 0,
  previewSeq: 0,
};

// ---------------------------------------------------------------- api
async function api(path, body, raw) {
  const opts = { method: body === undefined ? "GET" : "POST", headers: { "X-Badge-Shelf-Token": TOKEN } };
  if (body !== undefined) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  }
  const res = await fetch(path, opts);
  if (!res.ok) {
    let msg = res.status + " " + res.statusText;
    try { msg = (await res.json()).error || msg; } catch (e) { /* not json */ }
    throw new Error(msg);
  }
  return raw ? res.blob() : res.json();
}

// ---------------------------------------------------------------- helpers
function el(tag, props, ...kids) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (k === "class") n.className = v;
    else if (k === "text") n.textContent = v;
    else if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
    else if (k === "dataset") Object.assign(n.dataset, v);
    else if (v === true) n.setAttribute(k, "");
    else if (v !== false && v != null) n.setAttribute(k, v);
  }
  for (const kid of kids.flat()) if (kid != null) n.append(kid);
  return n;
}

function toast(msg, isError) {
  const t = $("toast");
  t.textContent = msg;
  t.className = "toast" + (isError ? " error" : "");
  t.hidden = false;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => { t.hidden = true; }, isError ? 6000 : 3200);
}

function setDirty(d) {
  state.dirty = d;
  const s = $("status");
  s.textContent = d ? "Unsaved changes" : "Saved";
  s.className = "status" + (d ? " dirty" : "");
}

function slug(text) {
  return String(text).toLowerCase().replace(/[^a-z0-9._-]+/g, "-").replace(/^[-.]+|[-.]+$/g, "").slice(0, 80) || "badge";
}

function uniqueId(base) {
  const ids = new Set(allBadges().map((b) => b.id));
  let id = slug(base), n = 2;
  while (ids.has(id)) id = slug(base) + "-" + n++;
  return id;
}

function allBadges() {
  return state.cfg.groups.flatMap((g) => g.badges);
}

function changed(structural) {
  setDirty(true);
  if (structural) renderGroups();
  updateCounter();
  schedulePreview();
}

// ---------------------------------------------------------------- settings
function bindSettings() {
  const c = state.cfg;
  const sel = $("theme");
  sel.replaceChildren(...state.themes.map((t) => el("option", { value: t.name, text: t.name })));
  if (typeof c.theme === "string") sel.value = c.theme;
  else {
    sel.append(el("option", { value: "__custom", text: "custom (from config)" }));
    sel.value = "__custom";
  }
  paintSwatch();

  $("style").value = c.style;
  $("asset_dir").value = c.asset_dir;
  $("uppercase").checked = c.uppercase;
  $("rounded").checked = c.rounded;
  $("banner_enabled").checked = c.banner.enabled;
  $("banner_title").value = c.banner.title;
  $("banner_tagline").value = c.banner.tagline;
  $("intro").value = c.intro;
  $("outro").value = c.outro;
  $("banner_fields").hidden = !c.banner.enabled;
}

function paintSwatch() {
  const name = typeof state.cfg.theme === "string" ? state.cfg.theme : (state.cfg.theme.base || "shelf");
  const t = state.themes.find((x) => x.name === name) || state.themes[0];
  const [a, b] = $("swatch").children;
  a.style.background = t.label_bg;
  b.style.background = t.message_bg;
}

function wireSettings() {
  const c = () => state.cfg;
  $("theme").addEventListener("change", (e) => { if (e.target.value !== "__custom") { c().theme = e.target.value; paintSwatch(); changed(); } });
  $("style").addEventListener("change", (e) => { c().style = e.target.value; changed(); });
  $("asset_dir").addEventListener("input", (e) => { c().asset_dir = e.target.value.trim() || "assets"; changed(); });
  $("uppercase").addEventListener("change", (e) => { c().uppercase = e.target.checked; changed(); });
  $("rounded").addEventListener("change", (e) => { c().rounded = e.target.checked; changed(); });
  $("banner_enabled").addEventListener("change", (e) => {
    c().banner.enabled = e.target.checked;
    $("banner_fields").hidden = !e.target.checked;
    changed();
  });
  $("banner_title").addEventListener("input", (e) => { c().banner.title = e.target.value; changed(); });
  $("banner_tagline").addEventListener("input", (e) => { c().banner.tagline = e.target.value; changed(); });
  $("intro").addEventListener("input", (e) => { c().intro = e.target.value; changed(); });
  $("outro").addEventListener("input", (e) => { c().outro = e.target.value; changed(); });
  $("filter").addEventListener("input", applyFilter);
  $("add-group").addEventListener("click", () => {
    state.cfg.groups.push({ title: "New group", badges: [] });
    changed(true);
    const inputs = document.querySelectorAll(".group-head input");
    inputs[inputs.length - 1].select();
  });
}

// ---------------------------------------------------------------- groups + rows
function move(arr, from, to) {
  const [x] = arr.splice(from, 1);
  arr.splice(to, 0, x);
}

function renderGroups() {
  const root = $("groups");
  const groups = state.cfg.groups;
  root.replaceChildren(...groups.map((g, gi) => {
    const title = el("input", { type: "text", value: g.title, "aria-label": "Group title", maxlength: 100 });
    title.addEventListener("input", () => { g.title = title.value; changed(); });
    const head = el("div", { class: "group-head" },
      title,
      el("span", { class: "count", text: String(g.badges.length) }),
      el("button", { type: "button", class: "icon", title: "Move group up", text: "↑", disabled: gi === 0,
        onclick: () => { move(groups, gi, gi - 1); changed(true); } }),
      el("button", { type: "button", class: "icon", title: "Move group down", text: "↓", disabled: gi === groups.length - 1,
        onclick: () => { move(groups, gi, gi + 1); changed(true); } }),
      el("button", { type: "button", title: "Add a badge to this group", text: "+ Badge",
        onclick: () => {
          const id = uniqueId("new-badge");
          g.badges.push({ id, label: "New badge", message: "short words", url: "", icon: "monogram", enabled: true });
          state.open.add(id);
          changed(true);
        } }),
      el("button", { type: "button", class: "icon danger", title: g.badges.length ? "Delete group (its badges move to the previous group)" : "Delete group",
        text: "✕", disabled: groups.length === 1,
        onclick: () => {
          const target = groups[gi === 0 ? 1 : gi - 1];
          target.badges.push(...g.badges);
          groups.splice(gi, 1);
          changed(true);
        } }));
    const list = el("div", { class: "badges", dataset: { gi: String(gi) } });
    if (!g.badges.length) list.append(el("div", { class: "empty", text: "Empty group. Drag badges here." }));
    g.badges.forEach((b, bi) => list.append(renderRow(g, gi, b, bi)));
    wireDropZone(list, gi);
    return el("div", { class: "group" }, head, list);
  }));
  applyFilter();
}

function renderRow(g, gi, b, bi) {
  const row = el("div", { class: "badge-row" + (b.enabled ? "" : " off"), dataset: { id: b.id, gi: String(gi), bi: String(bi) } });
  const grip = el("span", { class: "grip", title: "Drag to reorder", text: "⁙⁙", "aria-hidden": "true" });
  const on = el("input", { type: "checkbox", title: "Show this badge", "aria-label": "Show " + b.label });
  on.checked = b.enabled;
  on.addEventListener("change", () => { b.enabled = on.checked; row.classList.toggle("off", !b.enabled); changed(); });
  const label = el("input", { type: "text", value: b.label, maxlength: 60, "aria-label": "Label", placeholder: "Label", class: "label" });
  label.addEventListener("input", () => { b.label = label.value; changed(); });
  const msg = el("input", { type: "text", value: b.message, maxlength: 60, "aria-label": "Message", placeholder: "Message" });
  msg.addEventListener("input", () => { b.message = msg.value; changed(); });

  const details = el("div", { class: "details" });
  details.hidden = !state.open.has(b.id);
  const moreBtn = el("button", { type: "button", class: "icon", title: "More settings", text: "⋯", "aria-expanded": String(!details.hidden) });
  moreBtn.addEventListener("click", () => {
    details.hidden = !details.hidden;
    moreBtn.setAttribute("aria-expanded", String(!details.hidden));
    if (details.hidden) state.open.delete(b.id); else state.open.add(b.id);
  });
  const groups = state.cfg.groups;
  const btns = el("span", { class: "btns" },
    moreBtn,
    el("button", { type: "button", class: "icon", title: "Move up", text: "↑", disabled: gi === 0 && bi === 0,
      onclick: () => moveBadge(gi, bi, -1) }),
    el("button", { type: "button", class: "icon", title: "Move down", text: "↓",
      disabled: gi === groups.length - 1 && bi === g.badges.length - 1, onclick: () => moveBadge(gi, bi, 1) }));

  // details: url, icon, group, theme, delete
  const url = el("input", { type: "text", value: b.url, placeholder: "https://github.com/user/repo", spellcheck: "false" });
  url.addEventListener("input", () => { b.url = url.value.trim(); changed(); });
  const icon = el("input", { type: "text", value: b.icon, placeholder: "icons/x.png | monogram | none | https://…", spellcheck: "false" });
  icon.addEventListener("change", () => { b.icon = icon.value.trim() || "none"; changed(); });
  const gsel = el("select", {}, ...groups.map((x, i) => el("option", { value: String(i), text: x.title || "(untitled)" })));
  gsel.value = String(gi);
  gsel.addEventListener("change", () => {
    const to = Number(gsel.value);
    g.badges.splice(bi, 1);
    groups[to].badges.push(b);
    changed(true);
  });
  const tsel = el("select", {}, el("option", { value: "", text: "shelf theme" }),
    ...state.themes.map((t) => el("option", { value: t.name, text: t.name })));
  tsel.value = typeof b.theme === "string" ? b.theme : "";
  tsel.addEventListener("change", () => { if (tsel.value) b.theme = tsel.value; else delete b.theme; changed(); });
  details.append(
    el("label", {}, "Link", url),
    el("label", {}, "Icon", icon),
    el("label", {}, "Group", gsel),
    el("label", {}, "Theme", tsel),
    el("button", { type: "button", class: "danger del", text: "Delete", title: "Remove this badge",
      onclick: () => { g.badges.splice(bi, 1); changed(true); } }));

  row.append(el("div", { class: "main" }, grip, on, label, msg, btns), details);

  // Drag only from the grip so text inputs keep normal selection.
  grip.addEventListener("mousedown", () => { row.draggable = true; });
  row.addEventListener("dragstart", (e) => {
    state.drag = { gi, bi };
    row.classList.add("dragging");
    e.dataTransfer.effectAllowed = "move";
    e.dataTransfer.setData("text/plain", b.id);
  });
  row.addEventListener("dragend", () => { row.draggable = false; row.classList.remove("dragging"); clearDropMarks(); state.drag = null; });
  row.addEventListener("dragover", (e) => {
    if (!state.drag) return;
    e.preventDefault();
    e.stopPropagation();
    clearDropMarks();
    const r = row.getBoundingClientRect();
    row.classList.add(e.clientY < r.top + r.height / 2 ? "drop-before" : "drop-after");
  });
  row.addEventListener("drop", (e) => {
    if (!state.drag) return;
    e.preventDefault();
    e.stopPropagation();
    const after = row.classList.contains("drop-after");
    dropAt(gi, bi + (after ? 1 : 0));
  });
  return row;
}

function wireDropZone(list, gi) {
  list.addEventListener("dragover", (e) => {
    if (!state.drag) return;
    e.preventDefault();
    clearDropMarks();
    list.classList.add("drop-target");
  });
  list.addEventListener("dragleave", (e) => { if (!list.contains(e.relatedTarget)) list.classList.remove("drop-target"); });
  list.addEventListener("drop", (e) => {
    if (!state.drag) return;
    e.preventDefault();
    dropAt(gi, state.cfg.groups[gi].badges.length);
  });
}

function clearDropMarks() {
  document.querySelectorAll(".drop-before,.drop-after,.drop-target").forEach((n) => n.classList.remove("drop-before", "drop-after", "drop-target"));
}

function dropAt(toG, toIndex) {
  const { gi, bi } = state.drag;
  const groups = state.cfg.groups;
  const [b] = groups[gi].badges.splice(bi, 1);
  if (gi === toG && bi < toIndex) toIndex -= 1;
  groups[toG].badges.splice(toIndex, 0, b);
  state.drag = null;
  changed(true);
}

function moveBadge(gi, bi, dir) {
  const groups = state.cfg.groups;
  const list = groups[gi].badges;
  const to = bi + dir;
  if (to >= 0 && to < list.length) move(list, bi, to);
  else if (dir < 0 && gi > 0) groups[gi - 1].badges.push(list.splice(bi, 1)[0]);
  else if (dir > 0 && gi < groups.length - 1) groups[gi + 1].badges.unshift(list.splice(bi, 1)[0]);
  changed(true);
}

function applyFilter() {
  const q = $("filter").value.trim().toLowerCase();
  document.querySelectorAll(".badge-row").forEach((row) => {
    const b = allBadges().find((x) => x.id === row.dataset.id);
    const hay = (b.label + " " + b.message + " " + b.id).toLowerCase();
    row.hidden = q !== "" && !hay.includes(q);
  });
}

function updateCounter() {
  const all = allBadges();
  const on = all.filter((b) => b.enabled).length;
  $("counter").textContent = `${on} of ${all.length} badges shown · ${state.cfg.groups.length} group${state.cfg.groups.length === 1 ? "" : "s"}`;
}

// ---------------------------------------------------------------- preview
function blobUrl(svg) {
  let u = state.urls.get(svg);
  if (!u) {
    u = URL.createObjectURL(new Blob([svg], { type: "image/svg+xml" }));
    state.urls.set(svg, u);
  }
  return u;
}

function schedulePreview() {
  clearTimeout(state.previewTimer);
  state.previewTimer = setTimeout(runPreview, 220);
}

async function runPreview() {
  const seq = ++state.previewSeq;
  try {
    const r = await api("/api/preview", { config: state.cfg });
    if (seq !== state.previewSeq) return;
    state.svgs = r.badges;
    state.banner = r.banner;
    $("snippet").value = r.snippet;
    $("warnings").replaceChildren(...r.warnings.map((w) => el("li", { text: w })));
    paintPreview();
  } catch (e) {
    if (seq === state.previewSeq) $("warnings").replaceChildren(el("li", { text: e.message }));
  }
}

function paintPreview() {
  const used = new Set();
  const build = () => {
    const kids = [];
    if (state.banner) {
      const u = blobUrl(state.banner); used.add(state.banner);
      kids.push(el("img", { class: "banner", src: u, alt: "banner" }));
    }
    if (state.cfg.intro.trim()) kids.push(el("p", { class: "intro", text: state.cfg.intro.trim() }));
    for (const g of state.cfg.groups) {
      const items = g.badges.filter((b) => b.enabled && state.svgs[b.id]);
      if (!items.length) continue;
      if (g.title.trim()) kids.push(el("h4", { text: g.title.trim() }));
      kids.push(el("div", { class: "row" }, ...items.map((b) => {
        const svg = state.svgs[b.id]; used.add(svg);
        return el("img", { src: blobUrl(svg), alt: b.label + ": " + b.message, title: "Edit " + b.label,
          onclick: () => focusRow(b.id) });
      })));
    }
    if (!kids.length) kids.push(el("p", { class: "nothing", text: "Nothing to show yet: turn on a badge or add one." }));
    return kids;
  };
  $("pv-dark").replaceChildren(...build());
  $("pv-light").replaceChildren(...build());
  for (const [svg, u] of state.urls) if (!used.has(svg)) { URL.revokeObjectURL(u); state.urls.delete(svg); }
}

function focusRow(id) {
  const row = document.querySelector(`.badge-row[data-id="${CSS.escape(id)}"]`);
  if (!row) return;
  $("filter").value = ""; applyFilter();
  row.scrollIntoView({ block: "center", behavior: "smooth" });
  row.classList.remove("flash"); void row.offsetWidth; row.classList.add("flash");
  row.querySelector("input.label").focus({ preventScroll: true });
}

// ---------------------------------------------------------------- actions
async function save() {
  try {
    const r = await api("/api/save", { config: state.cfg });
    setDirty(false);
    toast("Saved " + r.saved);
  } catch (e) { toast("Save failed: " + e.message, true); }
}

async function buildFiles() {
  try {
    const r = await api("/api/build", { config: state.cfg });
    setDirty(false);
    toast(`Wrote ${r.files.length} files to ${r.out_dir}`);
  } catch (e) { toast("Build failed: " + e.message, true); }
}

async function downloadZip() {
  try {
    const blob = await api("/api/zip", { config: state.cfg }, true);
    const a = el("a", { href: URL.createObjectURL(blob), download: "badge-shelf.zip" });
    document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  } catch (e) { toast("Zip failed: " + e.message, true); }
}

async function copySnippet() {
  const text = $("snippet").value;
  try { await navigator.clipboard.writeText(text); }
  catch (e) { $("snippet").select(); document.execCommand("copy"); }
  toast("Snippet copied");
}

// ---------------------------------------------------------------- boot
async function boot() {
  try {
    const r = await api("/api/config");
    state.cfg = r.config;
    state.themes = r.themes;
    $("meta").textContent = `${r.config.user ? r.config.user + " · " : ""}${r.config_path} → ${r.out_dir}/`;
  } catch (e) {
    toast("Could not load the config: " + e.message, true);
    return;
  }
  bindSettings();
  wireSettings();
  renderGroups();
  updateCounter();
  setDirty(false);
  runPreview();
  $("save").addEventListener("click", save);
  $("build").addEventListener("click", buildFiles);
  $("zip").addEventListener("click", downloadZip);
  $("copy").addEventListener("click", copySnippet);
  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") { e.preventDefault(); save(); }
  });
  window.addEventListener("beforeunload", (e) => { if (state.dirty) { e.preventDefault(); e.returnValue = ""; } });
}

boot();
