/* ================= ГЛОБАЛЬНІ НАЛАШТУВАННЯ ================= */
let reviews = JSON.parse(localStorage.getItem("reviews")) || [];
let activeFilter = 0;
let allTools = [];


/* ================= ІНІЦІАЛІЗАЦІЯ ================= */
document.addEventListener('DOMContentLoaded', () => {
    // 1. Завантаження даних інструментів
    const dataElement = document.getElementById('tools-json-data');
    if (dataElement) {
        try {
            allTools = JSON.parse(dataElement.textContent);
            initCatalogLogic();
        } catch (e) {
            console.error("Помилка JSON:", e);
        }
    }

    // 2. Ініціалізація відгуків
    initStars();
    renderReviews();

    // 3. Обробка форми замовлення (Telegram)
    document.querySelectorAll('#orderForm').forEach(form => {
        form.addEventListener('submit', handleOrderSubmit);
    });

    // 4. Обробка форми ремонту (Telegram)
    const repairForm = document.getElementById('repairForm');
    if (repairForm) {
        repairForm.addEventListener('submit', handleRepairSubmit);
    }
});

/* ================= ЛОГІКА КАТАЛОГУ ================= */
function initCatalogLogic() {
    const brandItems = document.querySelectorAll('.brand-item');
    const container = document.getElementById('modelsContainer');
    if (!brandItems.length || !container) return;

    brandItems.forEach(item => {
        item.addEventListener('click', () => {
            brandItems.forEach(i => i.classList.remove('active'));
            item.classList.add('active');

            const brand = item.dataset.brand;
            const brandTools = allTools.filter(t => t.brand === brand);

            document.getElementById('brandTitle').innerText = brand;
            document.getElementById('toolCount').innerText = `${brandTools.length} моделей`;

            container.innerHTML = brandTools.map(tool => `
                <div class="col-xl-4 col-md-6">
                    <div class="tool-card shadow-sm">
                        <div class="tool-img">
                            <img src="${escapeHtml(safeImageUrl(tool.image_url))}" alt="${escapeHtml(tool.name)}">
                        </div>
                        <div class="tool-info">
                            <div>
                                <div class="tool-title">${escapeHtml(tool.name)}</div>
                                <div class="tool-desc">${escapeHtml(tool.description || 'Надійний інструмент.')}</div>
                                <button class="btn-details" onclick="showFullDetails(${tool.id})">
                                    Детальніше...
                                </button>
                            </div>
                            <div class="tool-footer">
                                <div class="price">${tool.price_per_day} <small>грн/д</small></div>
                                <button class="btn btn-order" onclick="openOrderModal(${tool.id})">
                                    Замовити
                                </button>
                            </div>
                        </div>
                    </div>
                </div>`).join('');

            // Скрол до списку
            const offset = 120;
            const topPos = container.offsetTop - offset;
            window.scrollTo({ top: topPos, behavior: 'smooth' });
        });
    });

    if (brandItems.length > 0) brandItems[0].click();
}

/* ================= ФОРМИ ТА TELEGRAM ================= */

// Відправка замовлення
async function handleOrderSubmit(e) {
    e.preventDefault();
    await confirmBooking(e.target);
}

// Відправка ремонту
async function handleRepairSubmit(e) {
    e.preventDefault();
    const form = e.target;
    const button = form.querySelector('button[type="submit"]');
    const oldText = button ? button.textContent : '';
    if (button) { button.disabled = true; button.textContent = 'Надсилаємо…'; }
    try {
        const response = await fetch('/api/orders/repair', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                full_name: form.querySelector('input[type="text"]').value,
                phone: form.querySelector('input[type="tel"]').value,
                issue: form.querySelector('textarea').value
            })
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || 'Не вдалося надіслати заявку');
        alert(data.message || 'Заявку прийнято');
        form.reset();
    } catch (error) {
        alert(error.message || 'Сталася помилка з’єднання.');
    } finally {
        if (button) { button.disabled = false; button.textContent = oldText; }
    }
}

/* ================= МОДАЛКИ ================= */
window.showFullDetails = function(toolId) {
    const tool = allTools.find(t => t.id === toolId);
    if (!tool) return;

    document.getElementById('detailsTitle').innerText = `${tool.brand} ${tool.name}`;
    document.getElementById('detailsImage').src = safeImageUrl(tool.image_url);
    document.getElementById('detailsText').innerText = tool.description || 'Опис відсутній.';

    const specsContainer = document.getElementById('specsContainer');
    const specsEl = document.getElementById('detailsSpecs');

    if (tool.specs) {
        const lines = tool.specs.replace(/\\n/g, '\n').split('\n');
        specsEl.innerHTML = lines.map(line => {
            if (!line.trim()) return '';
            const [key, ...val] = line.split(':');
            return `<li class="mb-2" style="border-bottom: 1px dashed #ddd; padding-bottom: 4px;">
                        <strong>${escapeHtml(key.trim())}:</strong> ${escapeHtml(val.join(':').trim())}
                    </li>`;
        }).join('');
        specsContainer.style.display = 'block';
    } else {
        specsContainer.style.display = 'none';
    }

    document.getElementById('detailsPrice').innerHTML = `${tool.price_per_day} <small>грн/доба</small>`;
    document.getElementById('detailsOrderBtn').onclick = () => {
        bootstrap.Modal.getInstance(document.getElementById('detailsModal')).hide();
        setTimeout(() => openOrderModal(tool.id), 300);
    };

    bootstrap.Modal.getOrCreateInstance(document.getElementById('detailsModal')).show();
};

window.openOrderModal = function(id) {
    const input = document.getElementById('toolId');
    if (input) input.value = id;
    bootstrap.Modal.getOrCreateInstance(document.getElementById('orderModal')).show();
};

/* ================= СИСТЕМА ВІДГУКІВ ================= */
/* ---------- ВІДКРИТТЯ МОДАЛКИ ВІДГУКІВ ---------- */
/* ================= REVIEWS SYSTEM ================= */

/* ---------- OPEN MODAL ---------- */
window.openReviewsGallery = function () {
    const modalElement = document.getElementById("reviewsGalleryModal");

    if (!modalElement) return;

    const modal = bootstrap.Modal.getOrCreateInstance(modalElement);
    modal.show();

    renderReviews(activeFilter);
};

/* ---------- RENDER REVIEWS ---------- */
function renderReviews(filter = 0) {
    const container = document.getElementById("reviewsList");
    if (!container) return;

    container.innerHTML = "";

    const data = filter === 0
        ? reviews
        : reviews.filter(r => Number(r.stars) === Number(filter));

    if (data.length === 0) {
        container.innerHTML = `
            <p class="text-center text-muted p-3">
                Немає відгуків для цього рейтингу
            </p>`;
        updateAverage();
        return;
    }

    data.forEach(r => {
        container.innerHTML += createReviewCard(r);
    });

    updateAverage();
}

/* ---------- CREATE REVIEW HTML ---------- */
function createReviewCard(r) {
    return `
        <div class="review-card p-3 rounded-4 shadow-sm mb-3 bg-white border">
            <div class="d-flex justify-content-between align-items-center mb-1">
                <strong>${escapeHtml(r.name)}</strong>
                <span class="text-warning">${"⭐".repeat(r.stars)}</span>
            </div>

            <p class="mb-1 text-muted small">${escapeHtml(r.text)}</p>

            <div class="text-end text-muted" style="font-size: 11px;">
                ${r.date ? new Date(r.date).toLocaleDateString() : ""}
            </div>
        </div>
    `;
}

/* ---------- ADD REVIEW ---------- */
function addReview() {
    const nameEl = document.getElementById("reviewName");
    const textEl = document.getElementById("reviewText");
    const starEl = document.getElementById("starValue");

    const name = nameEl.value.trim();
    const text = textEl.value.trim();
    const stars = Number(starEl.value);

    if (!name || !text || !stars) {
        alert("Заповніть всі поля");
        return;
    }

    const newReview = {
        name,
        text,
        stars,
        date: Date.now()
    };

    reviews.unshift(newReview);
    localStorage.setItem("reviews", JSON.stringify(reviews));

    nameEl.value = "";
    textEl.value = "";
    starEl.value = "";

    resetStars();
    renderReviews(activeFilter);
}

/* ---------- STARS ---------- */
function initStars() {
    const stars = document.querySelectorAll("#starRatingContainer i");

    if (!stars.length) return;

    stars.forEach((star, index) => {
        star.addEventListener("click", () => {
            const value = index + 1;
            document.getElementById("starValue").value = value;

            stars.forEach((s, i) => {
                s.classList.toggle("text-warning", i < value);
                s.classList.toggle("bi-star-fill", i < value);
                s.classList.toggle("bi-star", i >= value);
            });
        });
    });
}

/* ---------- RESET STARS ---------- */
function resetStars() {
    const starInput = document.getElementById("starValue");
    if (starInput) starInput.value = "";

    document.querySelectorAll("#starRatingContainer i").forEach(s => {
        s.classList.remove("text-warning", "bi-star-fill");
        s.classList.add("bi-star");
    });
}

/* ---------- FILTER ---------- */
window.setReviewFilter = function (btn, rating) {
    activeFilter = rating;

    document.querySelectorAll(".filter-btn").forEach(b => {
        b.classList.remove("active");
    });

    btn.classList.add("active");

    renderReviews(rating);
};

/* ---------- AVERAGE RATING ---------- */
function updateAverage() {
    const el = document.getElementById("avgRating");
    if (!el) return;

    if (!reviews.length) {
        el.innerText = "0";
        return;
    }

    const avg =
        reviews.reduce((sum, r) => sum + Number(r.stars), 0) /
        reviews.length;

    el.innerText = avg.toFixed(1);
}

/* ---------- ESCAPE HTML ---------- */
function escapeHtml(text) {
    return String(text)
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");
}

function safeImageUrl(value) {
    const placeholder = '/static/img/tool-placeholder.svg';
    try {
        const url = new URL(value || placeholder, window.location.origin);
        return url.origin === window.location.origin && url.pathname.startsWith('/static/')
            ? url.href
            : placeholder;
    } catch (_) {
        return placeholder;
    }
}

/* ---------- INIT ---------- */
document.addEventListener("DOMContentLoaded", () => {
    initStars();
    renderReviews();
});
window.setFilter = function (btn, rating) {
    activeFilter = rating;

    // активна кнопка
    document.querySelectorAll(".filter-btn").forEach(b => {
        b.classList.remove("active");
        b.classList.add("btn-outline-secondary");
        b.classList.remove("btn-secondary", "text-white");
    });

    btn.classList.add("active");
    btn.classList.remove("btn-outline-secondary");
    btn.classList.add("btn-secondary", "text-white");

    renderReviews(rating);
};


        // Ініціалізація AOS
        AOS.init({
            duration: 800,
            once: true,
            offset: 100
        });

        // Дані інструментів з Jinja (якщо передаються)
        window.allTools = window.allTools || [];


/* ================= INDEX.HTML FUNCTIONS ================= */

/* --- Jinja tools data (index page) --- */
/* NOTE: Ця змінна встановлюється inline в index.html через Jinja2 тег перед підключенням main.js */

/* --- Відкриття бренду в модалці --- */
function openBrand(brandName) {
    const modalBody = document.getElementById('brandModalBody');
    document.getElementById('brandModalLabel').innerText = "Каталог: " + brandName;
    modalBody.innerHTML = '<div class="row g-3"></div>';
    const grid = modalBody.querySelector('.row');
    const filtered = (window.indexTools || []).filter(t => t.brand === brandName);

    filtered.forEach(tool => {
        const isAvail = tool.is_available;
        grid.innerHTML += `
            <div class="col-md-6">
                <div class="card h-100 tool-card glass-card p-3 text-center">
                <img src="${escapeHtml(safeImageUrl(tool.image_url))}" class="img-fluid rounded-4 mb-3 shadow-sm" alt="${escapeHtml(tool.name)}">
                    <h6 class="fw-bold mb-1">${escapeHtml(tool.name)}</h6>
                    <div class="mb-3"><span class="price-badge">${tool.price_per_day} ₴</span></div>
                    <button class="btn ${isAvail ? 'btn-dark' : 'btn-secondary'} btn-sm rounded-pill w-100" onclick="openSingleTool('${tool.id}')">
                        ${isAvail ? 'Детальніше' : 'ЗАЙНЯТО'}
                    </button>
                </div>
            </div>`;
    });
    new bootstrap.Modal(document.getElementById('brandModal')).show();
}

/* --- Відкриття одного інструменту --- */
function openSingleTool(toolId) {
    const tool = (window.indexTools || []).find(t => t.id == toolId);
    if (!tool) return;
    const modalBody = document.getElementById('brandModalBody');
    document.getElementById('brandModalLabel').innerText = tool.brand + " | " + tool.name;
    modalBody.innerHTML = `<div class="text-center p-3">
        <img src="${escapeHtml(safeImageUrl(tool.image_url))}" class="img-fluid rounded-5 mb-4 shadow-lg" style="max-height: 250px;" alt="${escapeHtml(tool.name)}">
        <h3 class="fw-bold">${escapeHtml(tool.name)}</h3>
        <p class="text-muted mb-4">${escapeHtml(tool.description || 'Професійна марка ' + tool.brand)}</p>
        <div class="bg-warning-subtle p-3 rounded-4 mb-4 border border-warning"><span class="h2 fw-bold">${tool.price_per_day} ₴</span> / доба</div>
        <button class="btn btn-warning btn-lg rounded-pill w-100 fw-bold py-3" onclick="openOrderForm('${tool.id}')">ЗАМОВИТИ</button>
    </div>`;
    new bootstrap.Modal(document.getElementById('brandModal')).show();
}

/* --- Відкриття форми замовлення --- */
function openOrderForm(toolId) {
    document.getElementById('orderToolId').value = toolId;
    new bootstrap.Modal(document.getElementById('orderModal')).show();
}

/* --- ANTI-SPAM --- */
let lastOrderTime = 0;

function isSpam() {
    const now = Date.now();
    if (now - lastOrderTime < 10000) {
        alert("Занадто багато запитів. Зачекайте 10 секунд.");
        return true;
    }
    lastOrderTime = now;
    return false;
}

/* --- Підтвердження замовлення (index) --- */
async function confirmBooking(form = document.querySelector('#orderForm')) {
    if (isSpam()) return;

    const field = (...ids) => ids.map(id => form.querySelector(`#${id}`)).find(Boolean);
    const nameInput = field('orderName', 'fullName');
    const phoneInput = field('orderPhone', 'phone');
    const toolInput = field('orderToolId', 'toolId');
    const daysInput = field('orderDays');
    const name = nameInput?.value.trim() || '';
    const phone = phoneInput?.value.trim() || '';
    const toolId = toolInput?.value;
    const days = Number(daysInput?.value || 1);

    const phoneRegex = /^\+?3?8?(0\d{9})$/;
    if (!phoneRegex.test(phone.replace(/\D/g, "").slice(-10))) {
        alert("Будь ласка, введіть коректний номер телефону.");
        return;
    }

    if (!name || name.length < 2 || !Number.isInteger(days) || days < 1 || days > 365) {
        alert("Перевірте ім’я та кількість днів оренди (від 1 до 365).");
        return;
    }

    try {
        const response = await fetch('/api/orders/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ tool_id: toolId, full_name: name, phone: phone, days: days })
        });
        const data = await response.json();

        if (data.status === "success") {
            alert("✅ Замовлення створено!");
            const modal = form.closest('.modal');
            if (modal) bootstrap.Modal.getOrCreateInstance(modal).hide();
            location.reload();
        } else {
            alert("Помилка: " + (data.detail || data.message || 'Не вдалося створити замовлення'));
        }
    } catch (err) {
        console.error(err);
        alert("Помилка відправки замовлення");
    }
}
