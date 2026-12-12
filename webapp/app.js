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
let toastTimer;

function loadCart() {
  try {
    const saved = JSON.parse(localStorage.getItem("coffee-cart") || "{}");
    return Object.fromEntries(Object.entries(saved).filter(([id, quantity]) => PRODUCTS.some((product) => product.id === id) && Number.isInteger(quantity) && quantity > 0 && quantity <= 20));
  } catch {
    return {};
  }
}

function saveCart() {
  localStorage.setItem("coffee-cart", JSON.stringify(cart));
}

function totalCount() {
  return Object.values(cart).reduce((sum, quantity) => sum + quantity, 0);
}

function totalPrice() {
  return PRODUCTS.reduce((sum, product) => sum + product.price * (cart[product.id] || 0), 0);
}

function renderProducts(category = document.querySelector(".category.active")?.dataset.category || "all") {
  const visible = PRODUCTS.filter((product) => category === "all" || product.category === category);
  grid.innerHTML = visible.map((product, index) => {
    const quantity = cart[product.id] || 0;
    return `<article class="product-card" style="animation-delay:${index * 45}ms">
      <div class="product-photo"><img src="${product.image}" alt="${product.name}" loading="lazy"><span class="product-category">${product.label}</span></div>
      <div class="product-info"><div class="product-title-row"><h3 class="product-title">${product.name}</h3><span class="product-price">${money(product.price)}</span></div>
      <p class="product-description">${product.description}</p>
      <button class="product-action ${quantity ? "in-cart" : ""}" type="button" data-add="${product.id}">${quantity ? `${quantity} ta savatda` : '<span class="action-plus" aria-hidden="true">+</span> Savatga qo‘shish'}</button></div>
    </article>`;
  }).join("");
}

function renderCart() {
  const count = totalCount();
  cartBar.hidden = count === 0;
  document.querySelector("#cart-count").textContent = count;
  document.querySelector("#cart-total").textContent = money(totalPrice());
  document.querySelector("#checkout-total").textContent = money(totalPrice());
  document.querySelector("#submit-total").textContent = money(totalPrice());
  document.querySelector("#checkout-items").innerHTML = PRODUCTS.filter((product) => cart[product.id]).map((product) =>
    `<div class="checkout-line"><span>${product.name} × ${cart[product.id]}</span><strong>${money(product.price * cart[product.id])}</strong></div>`,
  ).join("");
}

function update() {
  saveCart();
  renderCart();
}

function showToast(message) {
  const toast = document.querySelector("#toast");
  toast.textContent = message;
  toast.classList.add("visible");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove("visible"), 2400);
}

grid.addEventListener("click", (event) => {
  const button = event.target.closest("[data-add]");
  if (!button) return;
  const id = button.dataset.add;
  cart[id] = Math.min((cart[id] || 0) + 1, 20);
  update();
  button.classList.add("in-cart");
  button.innerHTML = `<span class="action-plus" aria-hidden="true">✓</span> ${cart[id]} ta savatda`;
  window.Telegram?.WebApp?.HapticFeedback?.impactOccurred("light");
});

document.querySelector(".categories").addEventListener("click", (event) => {
  const button = event.target.closest("[data-category]");
  if (!button) return;
  document.querySelectorAll(".category").forEach((item) => item.classList.toggle("active", item === button));
  renderProducts(button.dataset.category);
});

function openCheckout() {
  if (!totalCount()) return;
  renderCart();
  overlay.hidden = false;
  document.body.style.overflow = "hidden";
  window.Telegram?.WebApp?.HapticFeedback?.impactOccurred("light");
}

function closeCheckout() {
  overlay.hidden = true;
  document.body.style.overflow = "";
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
    renderProducts();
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

const telegramWebApp = window.Telegram?.WebApp;
const systemColorScheme = window.matchMedia("(prefers-color-scheme: dark)");

function applyColorScheme() {
  const scheme = telegramWebApp?.colorScheme || (systemColorScheme.matches ? "dark" : "light");
  document.documentElement.dataset.theme = scheme;
  document.querySelector('meta[name="theme-color"]').content = scheme === "dark" ? "#191c19" : "#f6f3eb";
}

applyColorScheme();
telegramWebApp?.onEvent?.("themeChanged", applyColorScheme);
systemColorScheme.addEventListener?.("change", applyColorScheme);
telegramWebApp?.ready();
telegramWebApp?.expand();
renderProducts("all");
renderCart();