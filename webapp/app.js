const PRODUCTS = [
  { id: "espresso", name: "Espresso", category: "hot", label: "ISSIQ", price: 18000, description: "Kuchli ta'm, sof qahva. 30 ml.", image: "https://images.unsplash.com/photo-1510707577719-ae7c14805e3a?auto=format&fit=crop&w=700&q=80" },
  { id: "americano", name: "Americano", category: "hot", label: "ISSIQ", price: 22000, description: "Espresso va qaynoq suv. 200 ml.", image: "https://images.unsplash.com/photo-1551030173-122aabc4489c?auto=format&fit=crop&w=700&q=80" },
  { id: "cappuccino", name: "Cappuccino", category: "hot", label: "KO‘P TANLANADI", price: 28000, description: "Espresso, sut va yumshoq ko‘pik. 250 ml.", image: "https://images.unsplash.com/photo-1572442388796-11668a67e53d?auto=format&fit=crop&w=700&q=80" },
  { id: "latte", name: "Latte", category: "hot", label: "ISSIQ", price: 30000, description: "Mayin sutli klassik qahva. 300 ml.", image: "https://images.unsplash.com/photo-1461023058943-07fcbe16d735?auto=format&fit=crop&w=700&q=80" },
  { id: "iced-latte", name: "Iced latte", category: "cold", label: "MUZLI", price: 32000, description: "Espresso, sovuq sut va muz. 350 ml.", image: "https://images.unsplash.com/photo-1517701604599-bb29b565090c?auto=format&fit=crop&w=700&q=80" },
  { id: "raf", name: "Raf coffee", category: "hot", label: "MAXSUS", price: 34000, description: "Qaymoqli, xushbo‘y va juda mayin. 250 ml.", image: "https://images.unsplash.com/photo-1498804103079-a6351b050096?auto=format&fit=crop&w=700&q=80" },
];

const money = (amount) => `${new Intl.NumberFormat("uz-UZ").format(amount)} so‘m`;
const grid = document.querySelector("#product-grid");
const cartBar = document.querySelector("#cart-bar");
const overlay = document.querySelector("#overlay");
const form = document.querySelector("#checkout-form");
const cart = loadCart();
const telegramWebApp = window.Telegram?.WebApp;
const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
let toastTimer;
let closeTimer;

const ICONS = {
  plus: [[12, 5, 12, 19], [5, 12, 19, 12]],
  minus: [[9, 12, 15, 12], [5, 12, 19, 12]],
  check: [[5, 12.5, 10, 17.5], [10, 17.5, 19.5, 7]],
};
const MORPH_MS = 90;

function drawIcon(svg, coordinates) {
  svg.querySelectorAll("path").forEach((path, index) => {
    const [x1, y1, x2, y2] = coordinates[index];
    path.setAttribute("d", `M${x1} ${y1}L${x2} ${y2}`);
  });
  svg._coordinates = coordinates;
}

function setIcon(svg, name, animate = true) {
  const target = ICONS[name];
  if (!svg || !target) return;
  const from = svg._coordinates;
  cancelAnimationFrame(svg._animationFrame);
  if (!from || !animate || reduceMotion) return drawIcon(svg, target);
  const start = performance.now();
  const step = (now) => {
    const progress = Math.min((now - start) / MORPH_MS, 1);
    const eased = 1 - (1 - progress) ** 3;
    drawIcon(svg, target.map((segment, index) => segment.map(
      (value, point) => from[index][point] + (value - from[index][point]) * eased,
    )));
    if (progress < 1) svg._animationFrame = requestAnimationFrame(step);
  };
  svg._animationFrame = requestAnimationFrame(step);
}

const iconSvg = (name) => `<svg class="ico" data-icon="${name}" viewBox="0 0 24 24" aria-hidden="true"><path/><path/></svg>`;

function initIcons(root = document) {
  root.querySelectorAll("svg.ico[data-icon]").forEach((svg) => setIcon(svg, svg.dataset.icon, false));
}

function loadCart() {
  try {
    const saved = JSON.parse(localStorage.getItem("coffee-cart") || "{}");
    return Object.fromEntries(Object.entries(saved).filter(([id, quantity]) => PRODUCTS.some((product) => product.id === id) && Number.isInteger(quantity) && quantity > 0 && quantity <= 20));
  } catch {
    return {};
  }
}

function saveCart() {
  try { localStorage.setItem("coffee-cart", JSON.stringify(cart)); } catch { /* storage may be unavailable */ }
}

function totalCount() {
  return Object.values(cart).reduce((sum, quantity) => sum + quantity, 0);
}

function totalPrice() {
  return PRODUCTS.reduce((sum, product) => sum + product.price * (cart[product.id] || 0), 0);
}

function renderProducts(category = document.querySelector(".category.active")?.dataset.category || "all") {
  if (!grid.dataset.rendered) {
    grid.innerHTML = PRODUCTS.map((product, index) => `
      <article class="product-card" data-category="${product.category}" style="animation-delay:${index * 45}ms">
        <div class="product-photo"><img src="${product.image}" alt="${product.name}" loading="lazy" decoding="async"><span class="product-category">${product.label}</span></div>
        <div class="product-info"><div class="product-title-row"><h3 class="product-title">${product.name}</h3><span class="product-price">${money(product.price)}</span></div>
        <p class="product-description">${product.description}</p>
        <button class="product-action" type="button" data-add="${product.id}" aria-pressed="false">${iconSvg("plus")}<span class="action-label">Savatga qo‘shish</span></button></div>
      </article>`).join("");
    grid.dataset.rendered = "true";
    initIcons(grid);
    PRODUCTS.forEach((product) => renderControl(product.id, false));
  }

  let visible = 0;
  grid.querySelectorAll(".product-card").forEach((card) => {
    const show = category === "all" || card.dataset.category === category;
    if (show && card.hidden) {
      card.hidden = false;
      card.classList.remove("entering");
      void card.offsetWidth;
      card.classList.add("entering");
    } else if (!show) {
      card.hidden = true;
    }
    if (show) visible += 1;
  });
  document.querySelector(".menu-count").textContent = `${visible} ta ichimlik`;
}

function renderCart() {
  const count = totalCount();
  cartBar.hidden = count === 0 || !overlay.hidden;
  document.querySelector("#cart-count").textContent = count;
  document.querySelector("#cart-total").textContent = money(totalPrice());
  document.querySelector("#checkout-total").textContent = money(totalPrice());
  document.querySelector("#submit-total").textContent = money(totalPrice());
  renderSheetLines();
}

function renderSheetLines() {
  const box = document.querySelector("#checkout-items");
  const ids = PRODUCTS.filter((product) => cart[product.id]).map((product) => product.id);
  box.querySelectorAll("[data-line]").forEach((line) => {
    if (!ids.includes(line.dataset.line)) line.remove();
  });
  ids.forEach((id) => {
    const product = PRODUCTS.find((item) => item.id === id);
    let line = box.querySelector(`[data-line="${id}"]`);
    if (!line) {
      line = document.createElement("div");
      line.className = "checkout-line";
      line.dataset.line = id;
      line.innerHTML = `<div class="line-name">${product.name}<small>${money(product.price)}</small></div>
        <div class="stepper"><button type="button" data-dec="${id}" aria-label="Kamaytirish">${iconSvg("minus")}</button><output></output><button type="button" data-inc="${id}" aria-label="Ko‘paytirish">${iconSvg("plus")}</button></div>
        <strong class="line-total"></strong>`;
      box.appendChild(line);
      initIcons(line);
    }
    line.querySelector("output").textContent = cart[id];
    line.querySelector(".line-total").textContent = money(product.price * cart[id]);
  });
}

function renderControl(id, animate = true) {
  const button = grid.querySelector(`[data-add="${id}"]`);
  if (!button) return;
  const quantity = cart[id] || 0;
  button.classList.toggle("in-cart", quantity > 0);
  button.setAttribute("aria-pressed", String(quantity > 0));
  button.querySelector(".action-label").textContent = quantity ? `${quantity} ta savatda` : "Savatga qo‘shish";
  setIcon(button.querySelector("svg.ico"), quantity ? "check" : "plus", animate);
}

function setQuantity(id, quantity) {
  const next = Math.max(0, Math.min(20, quantity));
  if (next === (cart[id] || 0)) return;
  if (next) cart[id] = next; else delete cart[id];
  saveCart();
  renderControl(id);
  renderCart();
  telegramWebApp?.HapticFeedback?.impactOccurred?.("light");
}

function showToast(message) {
  const toast = document.querySelector("#toast");
  toast.textContent = message;
  toast.classList.add("visible");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove("visible"), 2400);
}

document.addEventListener("click", (event) => {
  const button = event.target.closest("[data-add],[data-inc],[data-dec]");
  if (!button) return;
  event.preventDefault();
  const { add, inc, dec } = button.dataset;
  if (add) setQuantity(add, (cart[add] || 0) + 1);
  if (inc) setQuantity(inc, (cart[inc] || 0) + 1);
  if (dec) {
    setQuantity(dec, (cart[dec] || 0) - 1);
    if (!totalCount() && !overlay.hidden) closeCheckout();
  }
});

document.querySelector(".categories").addEventListener("click", (event) => {
  const button = event.target.closest("[data-category]");
  if (!button) return;
  document.querySelectorAll(".category").forEach((item) => item.classList.toggle("active", item === button));
  renderProducts(button.dataset.category);
  telegramWebApp?.HapticFeedback?.impactOccurred?.("light");
});

function openCheckout() {
  if (!totalCount()) return;
  clearTimeout(closeTimer);
  overlay.classList.remove("closing");
  overlay.hidden = false;
  renderCart();
  document.body.style.overflow = "hidden";
  telegramWebApp?.HapticFeedback?.impactOccurred?.("light");
}

function closeCheckout() {
  if (overlay.hidden || overlay.classList.contains("closing")) return;
  overlay.classList.add("closing");
  closeTimer = setTimeout(() => {
    overlay.hidden = true;
    overlay.classList.remove("closing");
    document.body.style.overflow = "";
    renderCart();
  }, reduceMotion ? 0 : 180);
}

cartBar.addEventListener("click", openCheckout);
document.querySelector("#close-checkout").addEventListener("click", closeCheckout);
overlay.addEventListener("click", (event) => { if (event.target === overlay) closeCheckout(); });

document.querySelectorAll('input[name="fulfillment"]').forEach((input) => {
  input.addEventListener("change", () => {
    const delivery = input.value === "delivery" && input.checked;
    document.querySelector("#address-wrap").hidden = !delivery;
    document.querySelector("#customer-address").required = delivery;
    document.querySelectorAll(".fulfillment-option").forEach((label) => label.classList.toggle("selected", label.contains(input) && input.checked));
  });
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!form.reportValidity() || !totalCount()) return;
  const data = new FormData(form);
  const payload = {
    items: PRODUCTS.filter((product) => cart[product.id]).map((product) => ({ id: product.id, quantity: cart[product.id] })),
    name: data.get("name").trim(),
    phone: data.get("phone").trim(),
    fulfillment: data.get("fulfillment"),
    address: data.get("address").trim(),
    note: data.get("note").trim(),
  };
  const telegram = window.Telegram?.WebApp;
  if (!telegram?.initData) {
    showToast("Buyurtma berish uchun ilovani Telegram ichida oching.");
    return;
  }
  if (new Blob([JSON.stringify(payload)]).size > 4000) {
    showToast("Buyurtma hajmi juda katta.");
    return;
  }
  const submit = form.querySelector(".submit-order");
  submit.disabled = true;
  submit.querySelector("span").textContent = "Yuborilmoqda...";

  try {
    const response = await fetch("/api/orders", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Telegram-Init-Data": telegram.initData,
      },
      body: JSON.stringify(payload),
    });
    const result = await response.json();

    if (!response.ok || !result.ok) {
      throw new Error(result.error || "Buyurtmani yuborib bo'lmadi.");
    }

    Object.keys(cart).forEach((id) => delete cart[id]);
    saveCart();
    PRODUCTS.forEach((product) => renderControl(product.id));
    renderCart();
    closeCheckout();
    telegram.HapticFeedback?.notificationOccurred("success");
    telegram.showAlert?.(
      `Buyurtma qabul qilindi! Raqami: #${result.order_id}. Jami: ${money(result.total)}.`,
      () => telegram.close?.(),
    );
    if (!telegram.showAlert) {
      showToast(`Buyurtma qabul qilindi! Raqami: #${result.order_id}.`);
      telegram.close?.();
    }
  } catch (error) {
    telegram.HapticFeedback?.notificationOccurred("error");
    showToast(error.message || "Buyurtmani yuborib bo'lmadi.");
  } finally {
    submit.disabled = false;
    submit.querySelector("span").textContent = "Buyurtma berish";
  }
});

const systemColorScheme = window.matchMedia("(prefers-color-scheme: dark)");

function applyColorScheme() {
  const scheme = telegramWebApp?.colorScheme || (systemColorScheme.matches ? "dark" : "light");
  document.documentElement.dataset.theme = scheme;
  const background = scheme === "dark" ? "#191c19" : "#f6f3eb";
  document.querySelector('meta[name="theme-color"]').content = background;
  try {
    telegramWebApp?.setHeaderColor?.(background);
    telegramWebApp?.setBackgroundColor?.(background);
    telegramWebApp?.setBottomBarColor?.(background);
  } catch { /* older Telegram clients */ }
}

applyColorScheme();
telegramWebApp?.onEvent?.("themeChanged", applyColorScheme);
systemColorScheme.addEventListener?.("change", applyColorScheme);
telegramWebApp?.ready();
telegramWebApp?.expand();
renderProducts("all");
renderCart();