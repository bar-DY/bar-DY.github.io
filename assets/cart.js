const CART_KEY = "harbor-lane-cart";

function readCart() {
  try {
    return JSON.parse(localStorage.getItem(CART_KEY)) || [];
  } catch {
    return [];
  }
}

function writeCart(items) {
  localStorage.setItem(CART_KEY, JSON.stringify(items));
  updateCartCount();
}

function updateCartCount() {
  const count = readCart().reduce((sum, item) => sum + item.qty, 0);
  document.querySelectorAll(".cart-count").forEach((el) => (el.textContent = count));
}

function formatPrice(value) {
  return `$${value.toFixed(2)}`;
}

function addToCart(button) {
  const qtyInput = document.getElementById("qty");
  const qty = Math.max(1, parseInt(qtyInput ? qtyInput.value : "1", 10) || 1);
  const { id, title, price, image, url } = button.dataset;
  const cart = readCart();
  const existing = cart.find((item) => item.id === id);
  if (existing) {
    existing.qty += qty;
  } else {
    cart.push({ id, title, price: parseFloat(price), image, url, qty });
  }
  writeCart(cart);
  button.textContent = "Added to cart ✓";
  setTimeout(() => (button.textContent = "Add to cart"), 1500);
}

function renderCart() {
  const body = document.getElementById("cart-body");
  if (!body) return;
  const cart = readCart();
  const empty = document.getElementById("cart-empty");
  const filled = document.getElementById("cart-filled");
  if (cart.length === 0) {
    empty.hidden = false;
    filled.hidden = true;
    return;
  }
  empty.hidden = true;
  filled.hidden = false;
  body.innerHTML = "";
  let total = 0;
  cart.forEach((item, index) => {
    const line = item.price * item.qty;
    total += line;
    const row = document.createElement("tr");
    row.innerHTML = `
      <td><img src="${item.image}" alt=""></td>
      <td><a href="${item.url}">${item.title}</a></td>
      <td>${formatPrice(item.price)}</td>
      <td>${item.qty}</td>
      <td>${formatPrice(line)}</td>
      <td><button class="btn secondary" data-index="${index}">Remove</button></td>`;
    row.querySelector("button").addEventListener("click", () => {
      const next = readCart();
      next.splice(index, 1);
      writeCart(next);
      renderCart();
    });
    body.appendChild(row);
  });
  const shipping = total >= 50 ? 0 : 5.99;
  document.getElementById("cart-subtotal").textContent = formatPrice(total);
  document.getElementById("cart-shipping").textContent = shipping === 0 ? "Free" : formatPrice(shipping);
  document.getElementById("cart-total").textContent = formatPrice(total + shipping);
}

document.addEventListener("DOMContentLoaded", () => {
  updateCartCount();
  renderCart();
  document.querySelectorAll("[data-add-to-cart]").forEach((button) => {
    button.addEventListener("click", () => addToCart(button));
  });
  const checkout = document.getElementById("checkout-form");
  if (checkout) {
    checkout.addEventListener("submit", (event) => {
      event.preventDefault();
      document.getElementById("checkout-result").hidden = false;
    });
  }
});
