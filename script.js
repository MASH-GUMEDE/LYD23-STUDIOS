/* ==========================================
   LYD 23 STUDIOS
   COMPLETE JAVASCRIPT
========================================== */

"use strict";

/* ==========================================
   CLOTHING CATALOG
========================================== */

const catalog = [];
const WHATSAPP_NUMBER = "27608676999";
const WHATSAPP_DEFAULT_MESSAGE =
  "Hi LYD 23 Studios! I am interested in your collection and would like to know more before placing an order.";

function createWhatsAppUrl(message = WHATSAPP_DEFAULT_MESSAGE) {
  const url = new URL(`https://wa.me/${WHATSAPP_NUMBER}`);
  url.searchParams.set("text", message);
  return url.href;
}

document.querySelector("#whatsapp-float").href = createWhatsAppUrl();


/* ==========================================
   PREMIUM CLOTHING ICONS
========================================== */

const clothingShapes = {

  /* SHORT SLEEVE T-SHIRT */

  tshirt: `
    <path class="garment-fill"
      d="M113 66 L91 75 L52 116
         L83 149 L105 130
         L105 246 Q150 253 195 246
         L195 130 L217 149
         L248 116 L209 75
         L187 66
         Q150 94 113 66 Z"/>

    <path
      d="M113 66 Q150 113 187 66"
      class="garment-detail"
    />

    <path
      d="M105 239 Q150 246 195 239"
      class="garment-seam"
    />

    <path
      d="M105 130 L105 246
         M195 130 L195 246"
      class="garment-seam"
    />
  `,

  /* LONG SLEEVE T-SHIRT */

  longsleeve: `
    <path class="garment-fill"
      d="M113 65 L88 77
         L39 211 L76 225
         L105 139 L105 250
         Q150 257 195 250
         L195 139 L224 225
         L261 211 L212 77
         L187 65
         Q150 95 113 65 Z"/>

    <path
      d="M113 65 Q150 113 187 65"
      class="garment-detail"
    />

    <path
      d="M105 243 Q150 250 195 243
         M43 202 L80 216
         M220 216 L257 202"
      class="garment-seam"
    />
  `,

  /* HOODIE */

  hoodie: `
    <path class="garment-fill"
      d="M112 78
         Q100 48 119 30
         Q150 8 181 30
         Q200 48 188 78
         L215 90
         L259 211 L224 227
         L199 149 L199 264
         Q150 272 101 264
         L101 149 L76 227
         L41 211 L85 90 Z"/>

    <path
      d="M112 78 Q150 124 188 78"
      class="garment-detail"
    />

    <path
      d="M121 48 Q150 29 179 48"
      class="garment-seam"
    />

    <path
      d="M137 105 L132 145
         M163 105 L168 145"
      class="garment-detail"
    />

    <path
      d="M118 195
         Q150 188 182 195
         L190 237 L110 237 Z"
      class="garment-detail"
    />

    <path
      d="M101 255 Q150 263 199 255"
      class="garment-seam"
    />
  `,

  /* PANTS */

  pants: `
    <path class="garment-fill"
      d="M98 35 L202 35
         L216 269 L166 269
         L150 135 L134 269
         L84 269 Z"/>

    <path
      d="M98 59 L202 59
         M150 59 L150 135
         M87 258 L133 258
         M167 258 L213 258"
      class="garment-seam"
    />

    <path
      d="M98 68 L119 112
         M202 68 L181 112"
      class="garment-detail"
    />
  `,

  /* JERSEY */

  jersey: `
    <path class="garment-fill"
      d="M113 64 L89 76
         L49 118 L81 151
         L105 131 L105 250
         Q150 257 195 250
         L195 131 L219 151
         L251 118 L211 76
         L187 64
         Q150 95 113 64 Z"/>

    <path
      d="M113 64 Q150 112 187 64"
      class="garment-detail"
    />

    <path
      d="M105 154 L195 154
         M105 163 L195 163
         M105 243 Q150 250 195 243"
      class="garment-seam"
    />
  `,

  /* CAP */

  cap: `
    <path class="garment-fill"
      d="M67 170
         Q65 69 150 62
         Q235 69 233 170
         L233 183
         Q150 164 67 183 Z"/>

    <path class="garment-fill"
      d="M67 177
         Q150 154 233 177
         Q269 186 274 205
         Q150 232 26 205
         Q31 186 67 177 Z"/>

    <path
      d="M150 63 L150 166
         M80 170 Q150 150 220 170"
      class="garment-seam"
    />
  `
};


/* ==========================================
   DOM ELEMENTS
========================================== */

const categoriesContainer =
  document.querySelector("#categories");

const productArea =
  document.querySelector("#product-area");

const productsContainer =
  document.querySelector("#products");

const categoryTitle =
  document.querySelector("#category-title");

const backButton =
  document.querySelector("#back-button");


/* ==========================================
   REDUCED MOTION
========================================== */

function prefersReducedMotion() {
  return window.matchMedia(
    "(prefers-reduced-motion: reduce)"
  ).matches;
}


/* ==========================================
   GENERATE CATEGORIES
========================================== */

function renderCategories() {

  categoriesContainer.replaceChildren();

  catalog.forEach((category, index) => {

  const button = document.createElement("button");

  button.type = "button";
  button.className = "category";

  button.innerHTML = `
    <span class="category-number">
      0${index + 1} / COLLECTION
    </span>

    <div class="category-visual" aria-hidden="true">
      ${createClothingPreview(category.type)}
    </div>

    <div class="category-copy">
      <strong class="category-name">
        ${category.name}
      </strong>

      <span class="category-price">
        FROM ${formatCurrency(category.price)}
      </span>
    </div>

    <span class="category-arrow">
      EXPLORE COLLECTION ↗
    </span>
  `;

  button.addEventListener("click", () => {
    showCategory(category);
  });

  categoriesContainer.appendChild(button);

  });

}

async function loadCatalog() {

  try {
    const [catalogResponse, configResponse] = await Promise.all([
      fetch("/api/catalog"),
      fetch("/api/config")
    ]);

    if (!catalogResponse.ok || !configResponse.ok) {
      throw new Error("Store API request failed.");
    }

    const catalogData = await catalogResponse.json();
    const configData = await configResponse.json();

    if (!Array.isArray(catalogData) || catalogData.length !== 6) {
      throw new Error("Store catalog response is invalid.");
    }

    catalog.push(...catalogData);
    checkoutConfig.deliveryFee = configData.deliveryFeeZar;
    checkoutConfig.deliveryEstimate = configData.deliveryEstimate;
    checkoutConfig.paymentEnabled = configData.paymentEnabled === true;
    checkoutConfig.paymentMessage = configData.paymentMessage;
    checkoutConfig.paymentMethods = Array.isArray(configData.paymentMethods)
      ? configData.paymentMethods
      : [];
    paymentHeading.textContent = checkoutConfig.paymentEnabled
      ? "Secure PayFast checkout"
      : "PayFast checkout unavailable";
    paymentMessage.textContent = checkoutConfig.paymentMessage;
    const paymentMethods = document.querySelector("#payment-methods");
    paymentMethods.replaceChildren(
      ...checkoutConfig.paymentMethods.map((method) => {
        const item = document.createElement("li");
        item.textContent = method;
        return item;
      })
    );
    placeOrderButton.disabled =
      !checkoutConfig.paymentEnabled || cart.length === 0;
    placeOrderButton.textContent = checkoutConfig.paymentEnabled
      ? "Pay securely with PayFast"
      : "Payments Not Configured";

    cart.forEach(item => {
      const category = catalog.find(entry =>
        entry.id === item.categoryId &&
        entry.products.includes(item.name)
      );
      if (category) {
        item.price = category.price;
        item.type = category.type;
      }
    });

    saveCart();
    renderCart();
    renderCategories();
  } catch (error) {
    console.error("Could not load LYD Studios catalog.", error);
    const message = document.createElement("p");
    message.className = "catalog-error";
    message.setAttribute("role", "alert");
    message.textContent =
      "The collection is temporarily unavailable. Please refresh to try again.";
    categoriesContainer.replaceChildren(message);
  }

}

loadCatalog();


/* ==========================================
   CREATE CLOTHING ICON
========================================== */

function createClothingPreview(type) {

  return `
    <svg
      viewBox="0 0 300 310"
      xmlns="http://www.w3.org/2000/svg"
      role="img"
      aria-label="Clothing preview"
    >
      ${clothingShapes[type]}
    </svg>
  `;

}


/* ==========================================
   DISPLAY CATEGORY
========================================== */

function showCategory(category) {

  categoryTitle.textContent = category.name;
  document.querySelector("#category-breadcrumb").textContent =
    category.name;

  productsContainer.replaceChildren();

  productArea.hidden = false;

  category.products.forEach((name, index) => {

    createProductCard(category, name, index);

  });

  productArea.scrollIntoView({
    behavior: prefersReducedMotion()
      ? "auto"
      : "smooth",

    block: "start"
  });

}


/* ==========================================
   CREATE PRODUCT CARD
========================================== */

function createProductCard(category, name, index) {

  const card = document.createElement("article");

  card.className = "product-card";

  card.innerHTML = `
    <div class="product-visual">

      <span class="product-tag">
        LYD 23 / 00${index + 1}
      </span>

      ${createClothingPreview(category.type)}

    </div>

    <div class="product-info">

      <h4></h4>

      <p class="product-price"></p>

      <p class="product-description">
        LYD 23 Studios essential.
        Select a colour and size.
      </p>

      <span class="option-label">
        SELECT COLOUR
      </span>

      <div class="color-options"></div>

      <span class="option-label">
        SELECT SIZE
      </span>

      <div class="size-options"></div>

      <div
        class="selection-summary"
        aria-live="polite"
      ></div>

      <button
        type="button"
        class="add-to-cart"
      >
        ADD TO CART
      </button>

      <a
        class="product-whatsapp-link"
        target="_blank"
        rel="noopener noreferrer"
      >Ask about this piece ↗</a>

    </div>
  `;

  card.querySelector("h4").textContent = name;
  card.querySelector(".product-price").textContent =
    formatCurrency(category.price);

  const visual =
    card.querySelector(".product-visual");

  const colorContainer =
    card.querySelector(".color-options");

  const sizeContainer =
    card.querySelector(".size-options");

  const summary =
    card.querySelector(".selection-summary");
  const productWhatsAppLink =
    card.querySelector(".product-whatsapp-link");


  /* DEFAULT SELECTION */

  const selected = {
    color: "Black",
    size: category.id === "caps"
      ? "One Size"
      : "M"
  };


  /* ======================================
     CHANGE GARMENT COLOUR
  ====================================== */

  function updateClothingColor(color) {

    const colorCode =
      color === "Black"
        ? "#202020"
        : "#ffffff";

    visual.style.setProperty(
      "--garment-color",
      colorCode
    );

  }


  /* ======================================
     UPDATE SELECTION SUMMARY
  ====================================== */

  function updateSummary() {

    summary.textContent =
      `SELECTED: ${selected.color.toUpperCase()} / ` +
      `${selected.size.toUpperCase()} — ${formatCurrency(category.price)}`;

    productWhatsAppLink.href = createWhatsAppUrl(
      `${WHATSAPP_DEFAULT_MESSAGE} Product: ${name}; colour: ${selected.color}; size: ${selected.size}.`
    );

  }


  /* ======================================
     BLACK AND WHITE COLOURS
  ====================================== */

  ["Black", "White"].forEach(color => {

    const button = document.createElement("button");

    button.type = "button";

    button.className = "color-option";

    button.title = color;

    button.setAttribute(
      "aria-label",
      `Select ${color}`
    );

    button.innerHTML = `
      <span
        class="color-swatch ${color.toLowerCase()}"
      ></span>
    `;


    /* HOVER PREVIEW */

    button.addEventListener("mouseenter", () => {

      updateClothingColor(color);

    });


    /* RESTORE SELECTED COLOUR */

    button.addEventListener("mouseleave", () => {

      updateClothingColor(selected.color);

    });


    /* KEYBOARD PREVIEW */

    button.addEventListener("focus", () => {

      updateClothingColor(color);

    });


    button.addEventListener("blur", () => {

      updateClothingColor(selected.color);

    });


    /* SAVE SELECTED COLOUR */

    button.addEventListener("click", () => {

      selected.color = color;

      updateClothingColor(color);

      colorContainer
        .querySelectorAll(".color-option")
        .forEach(item => {

          item.setAttribute(
            "aria-pressed",
            String(item.title === selected.color)
          );

        });

      updateSummary();

    });


    button.setAttribute(
      "aria-pressed",
      String(selected.color === color)
    );

    colorContainer.appendChild(button);

  });


  /* ======================================
     CLOTHING SIZES
  ====================================== */

  const sizes =
    category.id === "caps"
      ? ["One Size"]
      : ["XS", "S", "M", "L", "XL"];


  sizes.forEach(size => {

    const button = document.createElement("button");

    button.type = "button";

    button.className = "size-option";

    button.textContent = size;

    button.setAttribute(
      "aria-pressed",
      String(selected.size === size)
    );


    button.addEventListener("click", () => {

      selected.size = size;

      sizeContainer
        .querySelectorAll(".size-option")
        .forEach(item => {

          item.setAttribute(
            "aria-pressed",
            String(item.textContent === size)
          );

        });

      updateSummary();

    });

    sizeContainer.appendChild(button);

  });


  /* INITIAL DISPLAY */

  updateClothingColor(selected.color);

  updateSummary();

  card.querySelector(".add-to-cart")
    .addEventListener("click", () => {

      addToCart({
        categoryId: category.id,
        categoryName: category.name,
        name,
        type: category.type,
        color: selected.color,
        size: selected.size,
        price: category.price
      });

    });

  productsContainer.appendChild(card);

}


/* ==========================================
   BACK TO CATEGORIES
========================================== */

function returnToCollections({ restoreScroll = true } = {}) {

  productArea.hidden = true;
  document.querySelector("#category-breadcrumb").textContent = "";

  if (restoreScroll) {
    document.querySelector(".collection-heading").scrollIntoView({
      behavior: prefersReducedMotion() ? "auto" : "smooth",
      block: "start"
    });
  }

}

backButton.addEventListener("click", () => returnToCollections());

document.querySelector("#collections-breadcrumb")
  .addEventListener("click", () => returnToCollections());


/* ==========================================
   SHOPPING CART
========================================== */

const CART_STORAGE_KEY = "lyd23-studios-cart";

const cartToggle = document.querySelector("#cart-toggle");
const cartClose = document.querySelector("#cart-close");
const cartDrawer = document.querySelector("#cart-drawer");
const cartBackdrop = document.querySelector("#cart-backdrop");
const cartItemsContainer = document.querySelector("#cart-items");
const cartCount = document.querySelector("#cart-count");
const cartTitleCount = document.querySelector("#cart-title-count");
const cartSubtotal = document.querySelector("#cart-subtotal");
const cartDelivery = document.querySelector("#cart-delivery");
const cartTotal = document.querySelector("#cart-total");
const continueShopping = document.querySelector("#continue-shopping");
const checkoutButton = document.querySelector("#checkout-button");

let cart = loadCart();

function formatCurrency(amount) {
  return new Intl.NumberFormat("en-ZA", {
    style: "currency",
    currency: "ZAR",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  }).format(amount);
}

function loadCart() {

  try {

    const savedCart = JSON.parse(
      localStorage.getItem(CART_STORAGE_KEY)
    );

    return Array.isArray(savedCart)
      ? savedCart.filter(item =>
          item && item.key && item.name && item.quantity > 0
        )
      : [];

  } catch (error) {

    return [];

  }

}

function saveCart() {
  try {
    localStorage.setItem(
      CART_STORAGE_KEY,
      JSON.stringify(cart)
    );
  } catch (error) {
    console.warn("Unable to save the LYD Studios cart.", error);
  }
}

function createCartKey(product) {

  return [
    product.categoryId,
    product.name,
    product.color,
    product.size
  ].join(":").toLowerCase().replace(/[^a-z0-9:-]/g, "-");

}

function addToCart(product) {

  const itemKey = createCartKey(product);
  const existingItem = cart.find(item => item.key === itemKey);

  if (existingItem) {

    existingItem.quantity += 1;

  } else {

    cart.push({
      ...product,
      key: itemKey,
      quantity: 1
    });

  }

  saveCart();
  renderCart();
  openCart();

}

function updateQuantity(itemKey, change) {

  const item = cart.find(cartItem => cartItem.key === itemKey);

  if (!item) {
    return;
  }

  item.quantity += change;

  if (item.quantity <= 0) {

    cart = cart.filter(cartItem =>
      cartItem.key !== itemKey
    );

  }

  saveCart();
  renderCart();

}

function removeCartItem(itemKey) {

  cart = cart.filter(item => item.key !== itemKey);

  saveCart();
  renderCart();

}

function calculateTotals() {

  const hasMissingPrice = cart.some(item =>
    typeof item.price !== "number"
  );

  if (cart.length === 0 || hasMissingPrice) {

    return null;

  }

  return cart.reduce((total, item) =>
    total + (item.price * item.quantity),
  0);

}

function renderCart() {

  const itemCount = cart.reduce((total, item) =>
    total + item.quantity,
  0);

  cartCount.textContent = itemCount;
  cartTitleCount.textContent = `(${itemCount})`;
  cartItemsContainer.replaceChildren();

  if (cart.length === 0) {

    const empty = document.createElement("div");
    const message = document.createElement("p");
    const supportLink = document.createElement("a");

    empty.className = "cart-empty";
    message.innerHTML = "YOUR CART IS EMPTY.<br>EXPLORE THE COLLECTION.";
    supportLink.className = "cart-empty-whatsapp";
    supportLink.href = createWhatsAppUrl();
    supportLink.target = "_blank";
    supportLink.rel = "noopener noreferrer";
    supportLink.textContent = "Questions? Chat with us ↗";
    empty.append(message, supportLink);

    cartItemsContainer.appendChild(empty);

  } else {

    cart.forEach(item => {

      const row = document.createElement("article");

      row.className = "cart-item";

      row.innerHTML = `
        <div class="cart-item-preview">
          ${createClothingPreview(item.type)}
        </div>

        <div class="cart-item-details">
          <h3></h3>
          <p class="cart-item-meta"></p>
          <p class="cart-item-line-total"></p>
          <a class="cart-item-whatsapp" target="_blank" rel="noopener noreferrer">
            Ask about this item ↗
          </a>

          <div class="cart-item-actions">
            <div class="quantity-controls">
              <button type="button" data-action="decrease" aria-label="Decrease quantity">−</button>
              <span></span>
              <button type="button" data-action="increase" aria-label="Increase quantity">+</button>
            </div>

            <button type="button" class="cart-remove">REMOVE</button>
          </div>
        </div>
      `;

      row.querySelector("h3").textContent = item.name;
      row.querySelector(".cart-item-meta").textContent =
        `${item.color} / ${item.size} — ${formatCurrency(item.price)} each`;
      row.querySelector(".cart-item-line-total").textContent =
        `LINE TOTAL ${formatCurrency(item.price * item.quantity)}`;
      row.querySelector(".cart-item-whatsapp").href = createWhatsAppUrl(
        `${WHATSAPP_DEFAULT_MESSAGE} Product: ${item.name}; colour: ${item.color}; size: ${item.size}.`
      );
      row.querySelector(".quantity-controls span")
        .textContent = item.quantity;

      row.querySelector('[data-action="decrease"]')
        .addEventListener("click", () => {
          updateQuantity(item.key, -1);
        });

      row.querySelector('[data-action="increase"]')
        .addEventListener("click", () => {
          updateQuantity(item.key, 1);
        });

      row.querySelector(".cart-remove")
        .addEventListener("click", () => {
          removeCartItem(item.key);
        });

      cartItemsContainer.appendChild(row);

    });

  }

  const subtotal = calculateTotals();

  cartDelivery.textContent = checkoutConfig.deliveryFee === null
    ? "To be confirmed"
    : formatCurrency(checkoutConfig.deliveryFee);

  if (subtotal === null) {

    cartSubtotal.textContent = cart.length ? "To be confirmed" : "R0.00";
    cartTotal.textContent = cart.length ? "To be confirmed" : "R0.00";
  } else {

    cartSubtotal.textContent = formatCurrency(subtotal);
    cartTotal.textContent = !cart.length
      ? formatCurrency(0)
      : checkoutConfig.deliveryFee === null
        ? "To be confirmed"
        : formatCurrency(subtotal + checkoutConfig.deliveryFee);

  }

  checkoutButton.disabled = cart.length === 0;

  if (document.querySelector("#checkout-view") &&
      !document.querySelector("#checkout-view").hidden) {
    renderCheckout();
  }

}

function openCart() {

  cartDrawer.classList.add("open");
  cartDrawer.setAttribute("aria-hidden", "false");
  cartDrawer.setAttribute("aria-modal", "true");
  cartToggle.setAttribute("aria-expanded", "true");
  cartBackdrop.hidden = false;
  document.body.classList.add("cart-open");
  cartClose.focus();

}

function closeCart() {

  cartDrawer.classList.remove("open");
  cartDrawer.setAttribute("aria-hidden", "true");
  cartDrawer.setAttribute("aria-modal", "false");
  cartToggle.setAttribute("aria-expanded", "false");
  cartBackdrop.hidden = true;
  document.body.classList.remove("cart-open");
  cartToggle.focus();

}

cartToggle.addEventListener("click", openCart);
cartClose.addEventListener("click", closeCart);
cartBackdrop.addEventListener("click", closeCart);
continueShopping.addEventListener("click", closeCart);

document.addEventListener("keydown", event => {

  if (event.key === "Escape" &&
      cartDrawer.classList.contains("open")) {
    closeCart();
  } else if (event.key === "Tab" &&
             cartDrawer.classList.contains("open")) {
    const focusable = cartDrawer.querySelectorAll(
      'button:not([disabled]), a[href], [tabindex]:not([tabindex="-1"])'
    );
    if (!focusable.length) return;

    const first = focusable[0];
    const last = focusable[focusable.length - 1];

    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  }

});

/* ==========================================
   CONFIGURABLE CHECKOUT
========================================== */

const checkoutConfig = {
  deliveryFee: null,
  deliveryEstimate: "Delivery timeframe to be confirmed",
  paymentEnabled: false,
  paymentMessage:
    "Online payment is unavailable until real product prices, delivery, PayFast credentials, and a public HTTPS address are configured."
};

const checkoutView = document.querySelector("#checkout-view");
const checkoutForm = document.querySelector("#checkout-form");
const checkoutClose = document.querySelector("#checkout-close");
const checkoutItems = document.querySelector("#checkout-items");
const checkoutSubtotal = document.querySelector("#checkout-subtotal");
const checkoutDelivery = document.querySelector("#checkout-delivery");
const checkoutTotal = document.querySelector("#checkout-total");
const deliveryNote = document.querySelector("#delivery-note");
const checkoutFormError = document.querySelector("#checkout-form-error");
const placeOrderButton = document.querySelector("#place-order-button");
const paymentHeading = document.querySelector("#payment-heading");
const paymentMessage = document.querySelector("#payment-message");
const checkoutWhatsAppLink =
  document.querySelector("#checkout-whatsapp-link");
const orderConfirmation = document.querySelector("#order-confirmation");
const confirmationDetails = document.querySelector("#confirmation-details");
const confirmationClose = document.querySelector("#confirmation-close");
const confirmationStatusLabel =
  document.querySelector("#confirmation-status-label");
const confirmationMessage =
  document.querySelector("#confirmation-message");
const refreshOrderStatusButton =
  document.querySelector("#refresh-order-status");
let orderSubmitting = false;
let checkoutIdempotencyKey = null;

renderCart();

function renderCheckout() {

  checkoutItems.replaceChildren();

  if (cart.length === 0) {
    checkoutItems.innerHTML =
      '<p class="checkout-empty">YOUR CART IS EMPTY.</p>';
  } else {
    cart.forEach(item => {
      const row = document.createElement("article");
      row.className = "checkout-item";
      row.innerHTML = `
        <div>
          <strong></strong>
          <span></span>
          <a class="checkout-item-whatsapp" target="_blank" rel="noopener noreferrer">
            Ask about this item ↗
          </a>
        </div>
        <strong></strong>
      `;
      row.querySelector("div strong").textContent = item.name;
      row.querySelector("div span").textContent =
        `${item.color} / ${item.size} × ${item.quantity}`;
      row.querySelector(".checkout-item-whatsapp").href =
        createWhatsAppUrl(
          `${WHATSAPP_DEFAULT_MESSAGE} Product: ${item.name}; colour: ${item.color}; size: ${item.size}.`
        );
      row.querySelector(":scope > strong").textContent =
        formatCurrency(item.price * item.quantity);
      checkoutItems.appendChild(row);
    });
  }

  const subtotal = calculateTotals() || 0;
  const firstItem = cart[0];
  checkoutWhatsAppLink.href = firstItem
    ? createWhatsAppUrl(
        `${WHATSAPP_DEFAULT_MESSAGE} I have a question about my order, including ${firstItem.name} (${firstItem.color}, size ${firstItem.size}).`
      )
    : createWhatsAppUrl();
  checkoutSubtotal.textContent = formatCurrency(subtotal);
  checkoutDelivery.textContent = checkoutConfig.deliveryFee === null
    ? "To be confirmed"
    : formatCurrency(checkoutConfig.deliveryFee);
  checkoutTotal.textContent = checkoutConfig.deliveryFee === null
    ? "To be confirmed"
    : formatCurrency(subtotal + checkoutConfig.deliveryFee);
  deliveryNote.textContent = checkoutConfig.deliveryEstimate;

}

function openCheckout() {

  if (cart.length === 0) return;

  closeCart();
  renderCheckout();
  checkoutView.hidden = false;
  checkoutForm.hidden = false;
  document.querySelector(".checkout-summary").hidden = false;
  orderConfirmation.hidden = true;
  placeOrderButton.disabled =
    !checkoutConfig.paymentEnabled || cart.length === 0;
  placeOrderButton.textContent = checkoutConfig.paymentEnabled
    ? "Pay securely with PayFast"
    : "Payments Not Configured";
  document.body.classList.add("checkout-open");
  window.scrollTo({
    behavior: prefersReducedMotion() ? "auto" : "smooth",
    top: 0
  });
  checkoutView.querySelector("input")?.focus();
  checkoutFormError.textContent = "";

}

function closeCheckout() {

  checkoutView.hidden = true;
  document.body.classList.remove("checkout-open");
  cartToggle.focus();

}

checkoutButton.addEventListener("click", openCheckout);
checkoutClose.addEventListener("click", closeCheckout);

function validateCheckoutForm() {

  const requiredFields =
    Array.from(checkoutForm.querySelectorAll("[required]"));
  const invalidFields = requiredFields.filter(field => {
    if (!field.value.trim()) return true;
    if (field.type === "email" &&
        !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(field.value.trim())) {
      return true;
    }
    return false;
  });

  requiredFields.forEach(field => {
    field.classList.toggle(
      "field-invalid",
      invalidFields.includes(field)
    );
  });

  if (invalidFields.length > 0) {
    checkoutFormError.textContent =
      "Please complete all required delivery details correctly.";
    invalidFields[0].focus();
    return false;
  }

  checkoutFormError.textContent = "";
  return true;

}

function createIdempotencyKey() {
  const bytes = new Uint8Array(16);
  crypto.getRandomValues(bytes);
  return Array.from(bytes, byte =>
    byte.toString(16).padStart(2, "0")
  ).join("");
}

function renderConfirmationFields(fields) {
  confirmationDetails.replaceChildren();
  fields.forEach(([label, value]) => {
    const field = document.createElement("div");
    const fieldLabel = document.createElement("span");
    const fieldValue = document.createElement("strong");
    fieldLabel.textContent = label;
    fieldValue.textContent = value || "Not provided";
    field.append(fieldLabel, fieldValue);
    confirmationDetails.appendChild(field);
  });
}

function removePurchasedItems(items) {
  items.forEach(purchased => {
    const key = createCartKey(purchased);
    const existing = cart.find(item => item.key === key);
    if (existing) {
      existing.quantity -= purchased.quantity;
    }
  });
  cart = cart.filter(item => item.quantity > 0);
  saveCart();
  renderCart();
}

let paymentReturnReference = null;

async function refreshPaymentStatus() {
  if (!paymentReturnReference) return;

  refreshOrderStatusButton.disabled = true;
  try {
    const response = await fetch(
      `/api/orders/${encodeURIComponent(paymentReturnReference)}/status`,
      { cache: "no-store" }
    );
    const order = await response.json();
    if (!response.ok) {
      throw new Error(order.error || "Unable to retrieve payment status.");
    }
    if (
      order.reference !== paymentReturnReference ||
      !Array.isArray(order.items) ||
      typeof order.paymentStatus !== "string"
    ) {
      throw new Error("The server returned an invalid payment status.");
    }

    let savedOrder = null;
    try {
      const saved = sessionStorage.getItem(
        `lyd23-order-${paymentReturnReference}`
      );
      savedOrder = saved ? JSON.parse(saved) : null;
    } catch (error) {
      console.warn("Unable to restore order details for confirmation.", error);
    }

    const paymentStatus = order.paymentStatus;
    const statusLabels = {
      paid: "Payment Confirmed",
      pending: "Payment Pending",
      failed: "Payment Failed",
      cancelled: "Payment Cancelled",
      not_started: "Payment Not Started"
    };
    const messages = {
      paid: "PayFast has confirmed your payment. Your order is confirmed.",
      pending: "Payment is awaiting PayFast confirmation. Your cart is unchanged; refresh this status before trying again.",
      failed: "PayFast reported that the payment failed. Your cart is unchanged.",
      cancelled: "The payment was cancelled. No payment has been confirmed and your cart is unchanged.",
      not_started: "No payment has been confirmed for this order."
    };
    confirmationStatusLabel.textContent =
      statusLabels[paymentStatus] || "Payment Status";
    confirmationMessage.textContent =
      messages[paymentStatus] || "Check with LYD Studios for the order status.";

    const customer = savedOrder && savedOrder.customer;
    const details = [
      ["Order Reference", order.reference],
      ["Order Status", statusLabels[paymentStatus] || paymentStatus]
    ];
    if (customer) {
      details.push(
        ["Full Name", customer.fullName],
        ["Email", customer.email],
        ["Contact Number", customer.phone],
        ["Delivery Address", customer.address],
        ["City", customer.city],
        ["Province", customer.province],
        ["Postal Code", customer.postalCode]
      );
    }
    order.items.forEach(item => {
      details.push([
        "Product",
        `${item.name} — ${item.color} / ${item.size} × ${item.quantity} (${formatCurrency(item.unitPriceMinor / 100)} each)`
      ]);
    });
    details.push(
      ["Subtotal", formatCurrency(order.subtotalMinor / 100)],
      ["Delivery", order.deliveryFeeMinor === null
        ? "To be confirmed"
        : formatCurrency(order.deliveryFeeMinor / 100)],
      ["Total", order.totalMinor === null
        ? "To be confirmed"
        : formatCurrency(order.totalMinor / 100)]
    );
    renderConfirmationFields(details);

    const statusCanChange = paymentStatus === "pending";
    refreshOrderStatusButton.hidden = !statusCanChange;
    refreshOrderStatusButton.textContent = "Refresh payment status";
    if (paymentStatus === "paid") {
      removePurchasedItems(order.items);
    }

    checkoutView.hidden = false;
    checkoutForm.hidden = true;
    document.querySelector(".checkout-summary").hidden = true;
    orderConfirmation.hidden = false;
    document.body.classList.add("checkout-open");
    window.scrollTo({ top: 0, behavior: "auto" });
  } catch (error) {
    checkoutView.hidden = false;
    checkoutForm.hidden = false;
    document.body.classList.add("checkout-open");
    checkoutFormError.textContent = error.message ||
      "Unable to retrieve payment status. Please try again.";
  } finally {
    refreshOrderStatusButton.disabled = false;
  }
}

refreshOrderStatusButton.addEventListener("click", refreshPaymentStatus);

async function handlePayfastReturn() {
  const query = new URLSearchParams(window.location.search);
  const result = query.get("payment");
  const reference = query.get("reference");
  if (
    !["return", "cancelled"].includes(result) ||
    !reference ||
    !/^LYD-[A-F0-9]{32}$/.test(reference)
  ) {
    return;
  }
  paymentReturnReference = reference;
  await refreshPaymentStatus();
}

checkoutForm.addEventListener("submit", async event => {

  event.preventDefault();

  if (orderSubmitting) return;
  if (cart.length === 0) {
    checkoutFormError.textContent =
      "Your cart is empty. Add a product before placing an order.";
    return;
  }
  if (!validateCheckoutForm()) return;
  if (!checkoutConfig.paymentEnabled) {
    checkoutFormError.textContent =
      "PayFast checkout is unavailable until real prices, delivery, merchant settings, and a public HTTPS address are configured.";
    return;
  }

  orderSubmitting = true;
  placeOrderButton.disabled = true;
  checkoutClose.disabled = true;
  placeOrderButton.textContent = "Preparing Secure Checkout...";

  try {
    if (!checkoutIdempotencyKey) {
      checkoutIdempotencyKey = createIdempotencyKey();
    }

    const formData = new FormData(checkoutForm);
    const customer = Object.fromEntries(
      Array.from(formData.entries()).map(([name, value]) => [
        name,
        String(value).trim()
      ])
    );
    const response = await fetch("/api/orders", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Idempotency-Key": checkoutIdempotencyKey
      },
      body: JSON.stringify({
        idempotencyKey: checkoutIdempotencyKey,
        customer,
        items: cart.map(item => ({
          categoryId: item.categoryId,
          name: item.name,
          color: item.color,
          size: item.size,
          quantity: item.quantity
        }))
      })
    });

    const order = await response.json();
    if (!response.ok) {
      throw new Error(order.error || "Secure checkout could not be started.");
    }
    if (
      typeof order.reference !== "string" ||
      !/^LYD-[A-F0-9]{32}$/.test(order.reference) ||
      !Number.isSafeInteger(order.totalMinor) ||
      order.paymentStatus === "paid"
    ) {
      throw new Error("The server returned an invalid payable order.");
    }

    sessionStorage.setItem(
      `lyd23-order-${order.reference}`,
      JSON.stringify({ customer })
    );
    window.location.assign(
      `/payfast/checkout/${encodeURIComponent(order.reference)}`
    );
  } catch (error) {
    checkoutFormError.textContent = error.message ||
      "Secure checkout could not be started. Please try again.";
  } finally {
    orderSubmitting = false;
    checkoutClose.disabled = false;
    if (!checkoutForm.hidden) {
      placeOrderButton.disabled =
        !checkoutConfig.paymentEnabled || cart.length === 0;
      placeOrderButton.textContent = checkoutConfig.paymentEnabled
        ? "Pay securely with PayFast"
        : "Payments Not Configured";
    }
  }

});

confirmationClose.addEventListener("click", () => {
  if (paymentReturnReference) {
    sessionStorage.removeItem(`lyd23-order-${paymentReturnReference}`);
  }
  closeCheckout();
});


/* ==========================================
   MOBILE NAVIGATION
========================================== */

const menuToggle =
  document.querySelector("#menu-toggle");

const navLinks =
  document.querySelector("#nav-links");


menuToggle.addEventListener("click", () => {

  const isOpen =
    navLinks.classList.toggle("active");

  menuToggle.setAttribute(
    "aria-expanded",
    String(isOpen)
  );

  menuToggle.setAttribute(
    "aria-label",
    isOpen
      ? "Close navigation"
      : "Open navigation"
  );

});


/* CLOSE MENU AFTER CLICK */

document.querySelectorAll(".nav-links a")
  .forEach(link => {

    link.addEventListener("click", () => {

      navLinks.classList.remove("active");

      menuToggle.setAttribute(
        "aria-expanded",
        "false"
      );

      menuToggle.setAttribute(
        "aria-label",
        "Open navigation"
      );

    });

document.addEventListener("keydown", event => {
    if (event.key === "Escape" &&
        navLinks.classList.contains("active")) {
      navLinks.classList.remove("active");
      menuToggle.setAttribute("aria-expanded", "false");
      menuToggle.setAttribute("aria-label", "Open navigation");
      menuToggle.focus();
    }
});

  });


/* ==========================================
   NAVIGATION SCROLL EFFECT
========================================== */

const header =
  document.querySelector(".site-header");

function updateHeader() {

  header.classList.toggle(
    "scrolled",
    window.scrollY > 50
  );

}

window.addEventListener(
  "scroll",
  updateHeader,
  { passive: true }
);

updateHeader();


/* ==========================================
   FOOTER YEAR
========================================== */

document.querySelector("#year").textContent =
  new Date().getFullYear();

handlePayfastReturn();


/* ==========================================
   INITIALIZATION COMPLETE
========================================== */

console.log("LYD 23 Studios initialized successfully.");
