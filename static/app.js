const state = { type: "", query: "", tag: "", items: [], allItems: [], activeItem: null };
const $ = (selector, root = document) => root.querySelector(selector);
const grid = $("#item-grid");
const toast = $("#toast");
let toastTimer;
let searchTimer;

function showToast(message) {
  toast.textContent = message;
  toast.classList.add("visible");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove("visible"), 2600);
}

async function request(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: { "Content-Type": "application/json", ...options.headers },
  });
  if (response.status === 204) return null;
  const payload = await response.json();
  if (!response.ok) {
    const message = payload.error?.message || payload.detail || "Something went wrong.";
    throw new Error(message);
  }
  return payload;
}

function parseTags(value) {
  return [...new Set(value.split(",").map((tag) => tag.trim()).filter(Boolean))];
}

function updateTypeFields(type, prefix) {
  const noteFields = $(`#${prefix}-note-fields`);
  const bookmarkFields = $(`#${prefix}-bookmark-fields`);
  const isBookmark = type === "bookmark";
  noteFields.classList.toggle("hidden", isBookmark);
  bookmarkFields.classList.toggle("hidden", !isBookmark);
  $(`#${prefix}-url`).required = isBookmark;
}

function addText(parent, tagName, className, value) {
  const node = document.createElement(tagName);
  if (className) node.className = className;
  node.textContent = value;
  parent.append(node);
  return node;
}

function formatDate(value) {
  return new Intl.DateTimeFormat(undefined, { month: "short", day: "numeric" }).format(new Date(value));
}

function updateTagOptions() {
  const select = $("#tag-filter");
  const selected = state.tag;
  select.replaceChildren(new Option("All tags", ""));
  const tags = [...new Set(state.allItems.flatMap((item) => item.tags))].sort((a, b) => a.localeCompare(b));
  for (const tag of tags) select.add(new Option(`# ${tag}`, tag));
  select.value = tags.some((tag) => tag.toLowerCase() === selected.toLowerCase())
    ? tags.find((tag) => tag.toLowerCase() === selected.toLowerCase())
    : "";
  state.tag = select.value;
}

function renderCard(item) {
  const card = document.createElement("article");
  card.className = `item-card ${item.type}`;

  const top = document.createElement("div");
  top.className = "item-card-top";
  const kind = addText(top, "span", "item-kind", "");
  addText(kind, "span", "kind-mark", item.type === "note" ? "▤" : "↗");
  kind.append(document.createTextNode(item.type));

  const actions = document.createElement("div");
  actions.className = "item-actions";
  const edit = addText(actions, "button", "icon-button", "↗");
  edit.type = "button";
  edit.setAttribute("aria-label", `Edit ${item.title}`);
  edit.title = "Edit";
  edit.addEventListener("click", () => openEdit(item));
  top.append(actions);
  card.append(top);

  addText(card, "h3", "", item.title);
  if (item.type === "bookmark") {
    const link = addText(card, "a", "bookmark-link", shortenUrl(item.url));
    link.href = item.url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.setAttribute("aria-label", `Open bookmark: ${item.title}`);
    link.append(document.createTextNode(" ↗"));
    if (item.description) addText(card, "p", "item-copy", item.description);
  } else if (item.body) {
    addText(card, "p", "item-copy", item.body);
  }

  const footer = document.createElement("div");
  footer.className = "item-card-footer";
  const tagList = document.createElement("div");
  tagList.className = "tag-list";
  for (const tag of item.tags) addText(tagList, "span", "tag-chip", `# ${tag}`);
  footer.append(tagList);
  addText(footer, "time", "item-date", formatDate(item.updated_at)).dateTime = item.updated_at;
  card.append(footer);
  return card;
}

function shortenUrl(value) {
  const url = new URL(value);
  return `${url.hostname}${url.pathname === "/" ? "" : url.pathname}`;
}

function render() {
  grid.replaceChildren(...state.items.map(renderCard));
  $("#empty-state").classList.toggle("hidden", state.items.length > 0);
  $("#result-count").textContent = `${state.items.length} ${state.items.length === 1 ? "item" : "items"}`;
  if (!state.items.length) {
    const isFiltered = Boolean(state.query || state.tag || state.type);
    $("#empty-title").textContent = isFiltered ? "Nothing found just yet." : "A fresh page.";
    $("#empty-copy").textContent = isFiltered
      ? "Try another search or clear a filter to see more of your library."
      : "Your library is ready when you are. Add a note or save a link above.";
  }
}

function updateCounts(items) {
  $("#all-count").textContent = items.length;
  $("#note-count").textContent = items.filter((item) => item.type === "note").length;
  $("#bookmark-count").textContent = items.filter((item) => item.type === "bookmark").length;
}

async function loadItems() {
  const params = new URLSearchParams();
  if (state.query) params.set("q", state.query);
  if (state.type) params.set("type", state.type);
  if (state.tag) params.set("tag", state.tag);
  const [items, allItems] = await Promise.all([
    request(`/api/items?${params}`),
    request("/api/items"),
  ]);
  state.items = items;
  state.allItems = allItems;
  updateCounts(allItems);
  updateTagOptions();
  render();
}

function openEdit(item) {
  state.activeItem = item;
  const form = $("#edit-form");
  form.elements.id.value = item.id;
  form.elements.type.value = item.type;
  form.elements.title.value = item.title;
  form.elements.tags.value = item.tags.join(", ");
  form.elements.body.value = item.body || "";
  form.elements.url.value = item.url || "";
  form.elements.description.value = item.description || "";
  updateTypeFields(item.type, "edit");
  $("#edit-dialog").showModal();
  $("#edit-title").focus();
}

$("#create-type").addEventListener("change", (event) => updateTypeFields(event.target.value, "create"));
$("#create-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const data = new FormData(form);
  const type = data.get("type");
  const payload = {
    type,
    title: data.get("title"),
    tags: parseTags(data.get("tags")),
    ...(type === "note"
      ? { body: data.get("body") }
      : { url: data.get("url"), description: data.get("description") }),
  };
  try {
    await request("/api/items", { method: "POST", body: JSON.stringify(payload) });
    form.reset();
    $("#create-type").value = type;
    updateTypeFields(type, "create");
    await loadItems();
    $("#create-title").focus();
    showToast(type === "note" ? "Note tucked away." : "Bookmark saved.");
  } catch (error) {
    showToast(error.message);
  }
});

$("#create-form").addEventListener("keydown", (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
    event.preventDefault();
    $("#create-form").requestSubmit();
  }
});

$("#search-input").addEventListener("input", (event) => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => {
    state.query = event.target.value.trim();
    loadItems().catch((error) => showToast(error.message));
  }, 180);
});

$("#tag-filter").addEventListener("change", (event) => {
  state.tag = event.target.value;
  loadItems().catch((error) => showToast(error.message));
});

document.querySelectorAll("[data-type-filter]").forEach((button) => {
  button.addEventListener("click", () => {
    state.type = button.dataset.typeFilter;
    document.querySelectorAll("[data-type-filter]").forEach((navButton) => {
      const active = navButton === button;
      navButton.classList.toggle("active", active);
      if (active) navButton.setAttribute("aria-current", "page");
      else navButton.removeAttribute("aria-current");
    });
    $("#current-section").textContent = state.type ? `${state.type.toUpperCase()}S` : "EVERYTHING";
    loadItems().catch((error) => showToast(error.message));
  });
});

$("#edit-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const data = new FormData(form);
  const type = data.get("type");
  const changes = {
    title: data.get("title"),
    tags: parseTags(data.get("tags")),
    ...(type === "note"
      ? { body: data.get("body") }
      : { url: data.get("url"), description: data.get("description") }),
  };
  try {
    await request(`/api/items/${data.get("id")}`, { method: "PATCH", body: JSON.stringify(changes) });
    $("#edit-dialog").close();
    await loadItems();
    showToast("Changes saved.");
  } catch (error) {
    showToast(error.message);
  }
});

async function deleteActiveItem() {
  if (!state.activeItem) return;
  if (!window.confirm(`Delete “${state.activeItem.title}”? This can’t be undone.`)) return;
  try {
    await request(`/api/items/${state.activeItem.id}`, { method: "DELETE" });
    $("#edit-dialog").close();
    state.activeItem = null;
    await loadItems();
    showToast("Item deleted.");
  } catch (error) {
    showToast(error.message);
  }
}

$("#delete-item").addEventListener("click", deleteActiveItem);
$("#close-dialog").addEventListener("click", () => $("#edit-dialog").close());
$("#cancel-edit").addEventListener("click", () => $("#edit-dialog").close());
$("#edit-dialog").addEventListener("close", () => { state.activeItem = null; });

document.addEventListener("keydown", (event) => {
  if (event.key === "/" && !event.ctrlKey && !event.metaKey && !event.altKey) {
    const target = event.target;
    if (target instanceof HTMLInputElement || target instanceof HTMLTextAreaElement || target instanceof HTMLSelectElement) return;
    event.preventDefault();
    $("#search-input").focus();
  }
});

$("#today-label").textContent = new Intl.DateTimeFormat(undefined, {
  weekday: "short", month: "short", day: "2-digit", year: "numeric",
}).format(new Date()).toUpperCase();
updateTypeFields("note", "create");
loadItems().catch((error) => showToast(error.message));
