const GROUPS = [
  { id: "mixed", label: "Mixed", description: "Grain, vegetables, and a little of everything.", color: "#d75d3c" },
  { id: "carbs", label: "Carbs", description: "Wheat, oats, and the many shapes of Shanxi grain.", color: "#c49a3b" },
  { id: "fiber", label: "Fiber", description: "Vegetable-forward dishes from northern Shanxi.", color: "#708c57" },
  { id: "soup", label: "Soup", description: "Warm bowls with herbs, grain, and slow-cooked broth.", color: "#d75d3c" },
  { id: "protein", label: "Protein", description: "Beef, lamb, and the dishes built around them.", color: "#9a4d36" },
  { id: "dairy", label: "Dairy", description: "Local dairy with fruit from the dry northern hills.", color: "#6a7d70" },
];

const DISHES = [
  {
    id: "knife-noodles", number: "01", category: "mixed", name: "Knife-cut noodles", short: "Dao Xiao Mian", image: "public/images/knife-cut-noodles.png",
    alt: "Steaming knife-cut wheat noodles with beef and scallions", price: "¥18–32", priceNote: "per bowl · sample range",
    summary: "Broad, uneven ribbons shaved straight from a block of dough. The edges stay tender while the center keeps a springy bite.",
    ingredients: ["wheat flour", "water", "beef or tomato broth", "scallion", "aged vinegar"],
    vegan: false, dietary: "Usually made with meat broth; ask for a vegetable broth.", allergens: ["Wheat / gluten", "Possible soy"],
    venue: { name: "Taiyuan Noodle Restaurant", place: "Taiyuan", href: "https://www.travelchinaguide.com/cityguides/shanxi/taiyuan/dining.htm" },
    source: [{ label: "Taiyuan dining guide", href: "https://www.travelchinaguide.com/cityguides/shanxi/taiyuan/dining.htm" }, { label: "Shanxi dish overview", href: "https://eatinginchina.co/en/destinations/shanxi/" }],
    note: "Look for the noodle chef shaving dough by hand, then choose a broth and vinegar to finish the bowl.",
  },
  {
    id: "guo-you-rou", number: "02", category: "mixed", name: "Overlord pork", short: "Guo You Rou", image: "public/images/overlord-pork.png",
    alt: "Shanxi pork stir-fry with black wood-ear mushrooms and scallions", price: "¥36–68", priceNote: "per plate · sample range",
    summary: "Pork is briefly fried, then finished with black wood-ear mushrooms, scallions, and a sharp splash of aged vinegar.",
    ingredients: ["pork", "black wood-ear mushrooms", "scallion", "soy sauce", "Shanxi aged vinegar", "starch"],
    vegan: false, dietary: "Contains pork.", allergens: ["Soy", "Possible wheat"],
    venue: { name: "Shanxi Huiguan · Sports Road", place: "Taiyuan", href: "https://www.cncn.com/meishi/taiyuan/store/1683" },
    source: [{ label: "Shanxi Huiguan menu listing", href: "https://www.cncn.com/meishi/taiyuan/store/1683" }, { label: "Shanxi food guide", href: "https://www.sxwlw.com/home/index/newsdet/id/15.html" }],
    note: "A celebrated Shanxi stir-fry. The vinegar should brighten the sauce, not cover the pork.",
  },
  {
    id: "kaolaolao", number: "03", category: "carbs", name: "Rolled oat nests", short: "Youmian Kaolaolao", image: "public/images/oat-noodle-rolls.png",
    alt: "Oat noodle rolls arranged in a round steamer with a dipping sauce", price: "¥18–36", priceNote: "per basket · sample range",
    summary: "Oat dough is rolled into small cylinders, steamed close together, and pulled apart at the table. The dip brings garlic, vinegar, or lamb gravy.",
    ingredients: ["naked oat flour", "water", "garlic", "vinegar", "chili or lamb sauce"],
    vegan: false, dietary: "Often served with lamb sauce; request an all-plant dip for a vegan version.", allergens: ["Oats", "Possible wheat / gluten"],
    venue: { name: "Shanxi Huiguan · Sports Road", place: "Taiyuan", href: "https://www.cncn.com/meishi/taiyuan/store/1683" },
    source: [{ label: "Shanxi Huiguan menu listing", href: "https://www.cncn.com/meishi/taiyuan/store/1683" }, { label: "Shanxi dish overview", href: "https://eatinginchina.co/en/destinations/shanxi/" }],
    note: "A northern highland staple. Ask which dipping sauce is made today; meat gravy is common alongside the rolls.",
  },
  {
    id: "hunyuan-liangfen", number: "04", category: "carbs", name: "Hunyuan potato jelly", short: "Hunyuan Liangfen", image: "public/images/hunyuan-liangfen.png",
    alt: "Chilled translucent potato-jelly ribbons with chili, garlic, and herbs", price: "¥10–22", priceNote: "per bowl · sample range",
    summary: "Cool, translucent ribbons made from potato starch, dressed with garlic, vinegar, scallion, and chili. A Datong-area street-food favorite.",
    ingredients: ["potato starch", "garlic", "vinegar", "soy sauce", "chili oil", "dried tofu"],
    vegan: true, dietary: "Often plant-based; confirm the chili oil and seasoning at the counter.", allergens: ["Soy", "Possible sesame"],
    venue: { name: "Shunhe Liangfen Shop", place: "Datong", href: "https://www.yungang.gov.cn/ygqrmzfz/zwgkzfgb/202410/01f09ccf83d54f00a34c465064ea3b55/files/f3c72ed94260498b9b612126ef471f45.pdf" },
    source: [{ label: "Datong local delicacies guide", href: "https://www.dt.gov.cn/dtszf/bumdtc/202502/876623c1c40a4b618d02f28318861845/files/aaed7dbcd3524e3bb4b9c716c0235308.pdf" }, { label: "Hunyuan shop registry", href: "https://www.yungang.gov.cn/ygqrmzfz/zwgkzfgb/202410/01f09ccf83d54f00a34c465064ea3b55/files/f3c72ed94260498b9b612126ef471f45.pdf" }],
    note: "The texture is the point: springy, cool, and ready to carry the sour heat of garlic and vinegar.",
  },
  {
    id: "daylily-salad", number: "05", category: "fiber", name: "Datong daylily salad", short: "Golden daylily · wood ear · aged vinegar", image: "public/images/datong-daylily-salad.png",
    alt: "Golden daylily buds with wood-ear mushroom, red pepper, and scallion", price: "¥20–38", priceNote: "per plate · sample range",
    summary: "Golden daylily buds tossed with wood-ear mushroom, garlic, and a little aged vinegar. Bright, savory, and a good counterpoint to rich noodles.",
    ingredients: ["Datong daylily buds", "wood-ear mushrooms", "garlic", "scallion", "aged vinegar", "chili"],
    vegan: true, dietary: "Plant-based when cooked without animal fat.", allergens: ["Possible soy", "Possible sesame"],
    venue: { name: "Datong Shanxi Huiguan", place: "Datong", href: "https://www.dt.gov.cn/dtszf/bumdtc/202502/876623c1c40a4b618d02f28318861845/files/aaed7dbcd3524e3bb4b9c716c0235308.pdf" },
    source: [{ label: "Datong local delicacies guide", href: "https://www.dt.gov.cn/dtszf/bumdtc/202502/876623c1c40a4b618d02f28318861845/files/aaed7dbcd3524e3bb4b9c716c0235308.pdf" }],
    note: "Datong is known for daylily. Ask whether the seasonal version is fresh or dried and rehydrated.",
  },
  {
    id: "taiyuan-tounao", number: "06", category: "soup", name: "Eight-treasure lamb soup", short: "Taiyuan TouNao", image: "public/images/taiyuan-tounao.png",
    alt: "Creamy lamb and lotus-root soup with a toasted bread on the side", price: "¥16–30", priceNote: "per bowl · sample range",
    summary: "A thick, gently herbal breakfast soup made with lamb, Shanxi yam, lotus root, and toasted flour. Pickled leek cuts through the richness.",
    ingredients: ["lamb", "Chinese yam", "lotus root", "toasted wheat flour", "wine lees", "astragalus", "pickled leek"],
    vegan: false, dietary: "Contains lamb and wheat. Traditionally served with a baked bread.", allergens: ["Wheat / gluten", "Alcohol from wine lees"],
    venue: { name: "Qingheyuan", place: "Taiyuan", href: "https://m.thepaper.cn/newsDetail_forward_2602542" },
    source: [{ label: "Shanxi Culture & Tourism", href: "https://www.sxwlw.com/home/index/newsdet/id/15.html" }, { label: "The Paper · Qingheyuan history", href: "https://m.thepaper.cn/newsDetail_forward_2602542" }],
    note: "A distinctly Taiyuan morning ritual. Some shops serve it seasonally, with the best-known version appearing in colder months.",
  },
  {
    id: "pingyao-beef", number: "07", category: "protein", name: "Pingyao spiced beef", short: "Pingyao Beef", image: "public/images/pingyao-beef.png",
    alt: "Thin slices of Pingyao spiced beef with scallion on a pale ceramic plate", price: "¥28–55", priceNote: "per plate · sample range",
    summary: "Beef cured and gently braised with a restrained mix of aromatics, then sliced thin so its texture and savory finish stay in focus.",
    ingredients: ["beef", "salt", "ginger", "star anise", "Sichuan pepper", "aged vinegar"],
    vegan: false, dietary: "Contains beef.", allergens: ["Check marinade for soy"],
    venue: { name: "Shanxi Huiguan · Sports Road", place: "Taiyuan", href: "https://www.cncn.com/meishi/taiyuan/store/1683" },
    source: [{ label: "Shanxi Huiguan menu listing", href: "https://www.cncn.com/meishi/taiyuan/store/1683" }, { label: "Shanxi dish overview", href: "https://eatinginchina.co/en/destinations/shanxi/" }],
    note: "A classic cold plate from Pingyao. Look for fine, even slices and a clean aromatic finish.",
  },
  {
    id: "sea-buckthorn-yogurt", number: "08", category: "dairy", name: "Sea-buckthorn yogurt", short: "Local dairy · highland berries", image: "public/images/sea-buckthorn-yogurt.png",
    alt: "A bowl of creamy yogurt topped with orange sea-buckthorn berries and oats", price: "¥12–26", priceNote: "per bowl · sample range",
    summary: "Creamy cultured milk topped with tart orange sea-buckthorn. The berry brings a bright, bracing note to a simple dairy bowl.",
    ingredients: ["cultured milk", "sea-buckthorn berries", "oats", "honey"],
    vegan: false, dietary: "Contains milk; honey may be added.", allergens: ["Dairy / lactose", "Oats"],
    venue: { name: "Gucheng Dairy tasting counter", place: "Shanyin County", href: "https://shanxi.chinatax.gov.cn/son/detail/sz-11406-3393-1794654" },
    source: [{ label: "Shanxi dairy and Gucheng yogurt", href: "https://shanxi.chinatax.gov.cn/son/detail/sz-11406-3393-1794654" }, { label: "Shanxi agricultural products brief", href: "https://xccys.moa.gov.cn/ncpjg/202003/t20200306_6338307.htm" }],
    note: "Shanxi’s Yanmen Pass pastoral belt supports a regional dairy tradition, while sea-buckthorn is a fitting highland fruit pairing.",
  },
];

const categoryFilters = document.getElementById("categoryFilters");
const catalog = document.getElementById("catalog");
const searchInput = document.getElementById("dishSearch");
const veganFilter = document.getElementById("veganFilter");
const resultCount = document.getElementById("resultCount");
const emptyState = document.getElementById("emptyState");
const dialog = document.getElementById("dishDialog");
const dialogContent = document.getElementById("dialogContent");
const savedFilter = document.getElementById("savedFilter");

let activeCategory = new URLSearchParams(location.search).get("group") || "all";
let searchTerm = new URLSearchParams(location.search).get("q") || "";
let veganOnly = new URLSearchParams(location.search).get("vegan") === "1";
let savedOnly = false;
let toastTimer;
let savedDishes = new Set();
try { savedDishes = new Set(JSON.parse(localStorage.getItem("westmount-saved") || "[]")); } catch { savedDishes = new Set(); }
searchInput.value = searchTerm;

const safe = (value) => String(value).replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char]);
const groupLabel = (id) => GROUPS.find((group) => group.id === id)?.label || "Mixed";

function syncUrl() {
  const params = new URLSearchParams();
  if (activeCategory !== "all") params.set("group", activeCategory);
  if (searchTerm.trim()) params.set("q", searchTerm.trim());
  if (veganOnly) params.set("vegan", "1");
  history.replaceState(null, "", `${location.pathname}${params.size ? `?${params}` : ""}${location.hash}`);
}

function renderFilters() {
  categoryFilters.innerHTML = `<button class="filter-chip" type="button" data-category="all" aria-pressed="${activeCategory === "all"}">All dishes</button>` + GROUPS.map((group) => `<button class="filter-chip" type="button" data-category="${group.id}" aria-pressed="${activeCategory === group.id}">${group.label}</button>`).join("");
}

function getVisibleDishes() {
  const query = searchTerm.trim().toLowerCase();
  return DISHES.filter((dish) => {
    const categoryMatch = activeCategory === "all" || dish.category === activeCategory;
    const veganMatch = !veganOnly || dish.vegan;
    const savedMatch = !savedOnly || savedDishes.has(dish.id);
    const text = [dish.name, dish.short, dish.summary, dish.note, dish.venue.name, dish.venue.place, ...dish.ingredients, ...dish.allergens].join(" ").toLowerCase();
    return categoryMatch && veganMatch && savedMatch && (!query || text.includes(query));
  });
}

function cardMarkup(dish, groupItems, index) {
  const placement = groupItems.length === 1 ? "is-wide" : index === 0 && groupItems.length > 1 ? "is-wide" : index === 1 ? "is-narrow" : "is-compact";
  const isSaved = savedDishes.has(dish.id);
  const labels = [dish.vegan ? `<span class="label-tag">Vegan</span>` : `<span class="label-tag is-orange">${dish.dietary.includes("Contains") ? safe(dish.dietary.split(".")[0]) : "Ask about ingredients"}</span>`];
  if (dish.allergens.length) labels.push(`<span class="label-tag">${safe(dish.allergens[0])}</span>`);
  return `<article class="dish-card ${placement}">
    <button class="dish-save" type="button" data-save="${dish.id}" aria-label="${isSaved ? "Remove from" : "Save to"} my notebook" aria-pressed="${isSaved}">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20.4 8.8c0 4.1-8.4 10-8.4 10s-8.4-5.9-8.4-10A4.4 4.4 0 0 1 12 6a4.4 4.4 0 0 1 8.4 2.8Z" /></svg>
    </button>
    <button class="dish-open" type="button" data-open="${dish.id}" aria-label="Open details for ${safe(dish.name)}">
      <div class="dish-photo-wrap"><img class="dish-photo" src="${dish.image}" alt="${safe(dish.alt)}" loading="lazy" /><span class="photo-index">${dish.number}</span><span class="dish-type">${safe(groupLabel(dish.category))}</span></div>
      <div class="dish-info"><div class="dish-meta"><span class="dish-name">${safe(dish.name)}</span><span class="dish-short">${safe(dish.short)}</span></div><span class="dish-price">${safe(dish.price)}<small>per serving</small></span></div>
      <p class="dish-excerpt">${safe(dish.summary)}</p>
      <div class="dish-labels">${labels.join("")}</div>
      <span class="card-open-hint">Open dish notes <span aria-hidden="true">→</span></span>
    </button>
  </article>`;
}

function renderCatalog() {
  const visible = getVisibleDishes();
  resultCount.textContent = `${visible.length} ${visible.length === 1 ? "dish" : "dishes"}`;
  emptyState.hidden = visible.length > 0;
  catalog.hidden = visible.length === 0;
  const shownGroups = GROUPS.filter((group) => visible.some((dish) => dish.category === group.id));
  catalog.innerHTML = shownGroups.map((group) => {
    const dishes = visible.filter((dish) => dish.category === group.id);
    return `<section class="catalog-group" data-group="${group.id}" aria-labelledby="group-${group.id}">
      <div class="group-label"><span class="group-number">${String(GROUPS.indexOf(group) + 1).padStart(2, "0")} / 06</span><div class="group-accent" style="background:${group.color}"></div><h3 class="group-title" id="group-${group.id}">${safe(group.label)}</h3><p class="group-desc">${safe(group.description)}</p></div>
      <div class="dish-grid">${dishes.map((dish, index) => cardMarkup(dish, dishes, index)).join("")}</div>
    </section>`;
  }).join("");
}

function render() {
  renderFilters();
  veganFilter.setAttribute("aria-pressed", String(veganOnly));
  savedFilter.setAttribute("aria-pressed", String(savedOnly));
  renderCatalog();
  syncUrl();
}

function detailMarkup(dish) {
  const tags = [dish.vegan ? `<span class="label-tag">Vegan</span>` : `<span class="label-tag is-orange">Not vegan</span>`, ...dish.allergens.map((allergen) => `<span class="label-tag">${safe(allergen)}</span>`)];
  const sources = dish.source.map((source) => `<a href="${safe(source.href)}" target="_blank" rel="noreferrer">${safe(source.label)} ↗</a>`).join("");
  return `<img class="dialog-photo" src="${dish.image}" alt="${safe(dish.alt)}" />
    <div class="dialog-info">
      <div class="dialog-category"><span class="dialog-number">${dish.number} / 08</span><span>·</span><span>${safe(groupLabel(dish.category))}</span></div>
      <h2 id="dialogTitle">${safe(dish.name)}</h2><p class="dialog-subtitle">${safe(dish.short)}</p>
      <p class="dialog-description">${safe(dish.summary)}</p>
      <dl class="detail-table">
        <div class="detail-row"><dt>Main ingredients</dt><dd>${dish.ingredients.map(safe).join(", ")}</dd></div>
        <div class="detail-row"><dt>Diet &amp; allergens</dt><dd>${tags.join("")}<br />${safe(dish.dietary)}</dd></div>
        <div class="detail-row"><dt>Example spot</dt><dd><a class="venue-link" href="${safe(dish.venue.href)}" target="_blank" rel="noreferrer">${safe(dish.venue.name)} ↗</a><br />${safe(dish.venue.place)}</dd></div>
        <div class="detail-row"><dt>Typical range</dt><dd><span class="price-band">${safe(dish.price)}</span><span class="price-note">${safe(dish.priceNote)} · prices vary</span></dd></div>
      </dl>
      <div class="dialog-source">${sources}</div>
      <p class="dish-excerpt">${safe(dish.note)}</p>
    </div>`;
}

function openDish(id) {
  const dish = DISHES.find((item) => item.id === id);
  if (!dish) return;
  dialogContent.innerHTML = detailMarkup(dish);
  dialog.showModal();
  document.body.classList.add("dialog-open");
}

function showToast(message) {
  const toast = document.getElementById("toast");
  toast.textContent = message;
  toast.classList.add("is-visible");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove("is-visible"), 1800);
}

function toggleSaved(id) {
  const dish = DISHES.find((item) => item.id === id);
  if (!dish) return;
  if (savedDishes.has(id)) {
    savedDishes.delete(id);
    showToast(`${dish.name} removed from your notebook`);
  } else {
    savedDishes.add(id);
    showToast(`${dish.name} saved to your notebook`);
  }
  try { localStorage.setItem("westmount-saved", JSON.stringify([...savedDishes])); } catch { /* local saving is optional */ }
  render();
}

categoryFilters.addEventListener("click", (event) => {
  const button = event.target.closest("[data-category]");
  if (!button) return;
  activeCategory = button.dataset.category;
  render();
});

catalog.addEventListener("click", (event) => {
  const save = event.target.closest("[data-save]");
  if (save) { event.stopPropagation(); toggleSaved(save.dataset.save); return; }
  const open = event.target.closest("[data-open]");
  if (open) openDish(open.dataset.open);
});

searchInput.addEventListener("input", () => { searchTerm = searchInput.value; render(); });
veganFilter.addEventListener("click", () => { veganOnly = !veganOnly; render(); });
savedFilter.addEventListener("click", () => { savedOnly = !savedOnly; render(); });
document.getElementById("clearFilters").addEventListener("click", () => {
  activeCategory = "all"; searchTerm = ""; veganOnly = false; savedOnly = false; searchInput.value = ""; render(); searchInput.focus();
});
dialog.querySelector(".dialog-close").addEventListener("click", () => dialog.close());
dialog.addEventListener("click", (event) => { if (event.target === dialog) dialog.close(); });
dialog.addEventListener("close", () => document.body.classList.remove("dialog-open"));

const menuToggle = document.querySelector(".menu-toggle");
menuToggle.addEventListener("click", () => {
  const open = menuToggle.getAttribute("aria-expanded") !== "true";
  menuToggle.setAttribute("aria-expanded", String(open));
  document.querySelector(".main-nav").classList.toggle("is-open", open);
  menuToggle.setAttribute("aria-label", open ? "Close menu" : "Open menu");
});
document.querySelectorAll(".main-nav a").forEach((link) => link.addEventListener("click", () => {
  menuToggle.setAttribute("aria-expanded", "false");
  document.querySelector(".main-nav").classList.remove("is-open");
}));
document.addEventListener("keydown", (event) => {
  if (event.key === "/" && !["INPUT", "TEXTAREA"].includes(document.activeElement.tagName)) { event.preventDefault(); searchInput.focus(); }
  if (event.key === "Escape" && document.activeElement === searchInput) { searchInput.blur(); }
});

render();
