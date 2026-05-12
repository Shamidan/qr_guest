// API Base URL
// В начале app.js добавь это
const API_URL = 'http://localhost:8000';

// Функция для проверки соединения
async function fetchWithErrorHandling(url, options = {}) {
    try {
        const response = await fetch(url, options);

        if (!response.ok) {
            const text = await response.text();
            console.error('Response error:', response.status, text);
            throw new Error(`HTTP ${response.status}: ${text.substring(0, 100)}`);
        }

        const contentType = response.headers.get('content-type');
        if (contentType && contentType.includes('application/json')) {
            return await response.json();
        } else {
            const text = await response.text();
            console.warn('Non-JSON response:', text);
            return text;
        }
    } catch (error) {
        console.error('Fetch error:', error);
        throw error;
    }
}

// Исправленная функция enterRoom
async function enterRoom() {
    const qrCode = document.getElementById('qrCode').value.trim();

    if (!qrCode) {
        alert('Введите QR-код');
        return;
    }

    console.log('Trying to enter room with QR:', qrCode);

    try {
        const url = `${API_URL}/room/by-qr/${encodeURIComponent(qrCode)}`;
        console.log('Fetching:', url);

        const response = await fetch(url);
        console.log('Response status:', response.status);
        console.log('Response headers:', response.headers);

        if (!response.ok) {
            const errorText = await response.text();
            console.error('Error response:', errorText);
            throw new Error(`Комната не найдена (${response.status})`);
        }

        const room = await response.json();
        console.log('Room data:', room);

        // Сохраняем информацию о комнате
        localStorage.setItem('roomId', room.room_id);
        localStorage.setItem('qrCode', qrCode);

        // Переходим на страницу комнаты
        window.location.href = 'room.html';

    } catch (error) {
        console.error('Enter room error:', error);
        alert('Ошибка: ' + error.message + '\n\nУбедитесь, что сервер запущен на http://localhost:8000');
    }
}

// Глобальные переменные
let roomId = null;
let cart = [];
let statusInterval = null;

// Инициализация при загрузке страницы
document.addEventListener('DOMContentLoaded', () => {
    const path = window.location.pathname;

    if (path.includes('room.html')) {
        initRoomPage();
    } else if (path.includes('order.html')) {
        initOrderPage();
    }
});

// ============ СТРАНИЦА КОМНАТЫ ============
async function initRoomPage() {
    roomId = localStorage.getItem('roomId');
    const qrCode = localStorage.getItem('qrCode');

    if (!roomId) {
        window.location.href = 'index.html';
        return;
    }

    document.getElementById('roomNumber').textContent = `${roomId} (${qrCode})`;

    await loadBarMenu();
    await loadServicesMenu();
    await loadOrders('all');  // <-- ЗАМЕНИЛИ НА ЭТО
    updateCartDisplay();
}

async function loadBarMenu() {
    try {
        const response = await fetch(`${API_URL}/menu/bar`);
        const items = await response.json();

        const container = document.getElementById('barMenu');
        container.innerHTML = items.map(item => `
            <div class="item-card">
                <h3>${item.name}</h3>
                <div class="item-price">${item.price || 100} ₽</div>
                <div class="item-controls">
                    <button onclick="addToCart('bar', '${item.name}', ${item.price || 100})">+</button>
                    <span id="count_${item.name}">0</span>
                    <button onclick="removeFromCart('bar', '${item.name}', ${item.price || 100})">-</button>
                </div>
            </div>
        `).join('');
    } catch (error) {
        console.error('Error loading bar menu:', error);
    }
}

async function loadServicesMenu() {
    try {
        const response = await fetch(`${API_URL}/menu/services`);
        const services = await response.json();

        const container = document.getElementById('servicesMenu');
        container.innerHTML = services.map(service => `
            <div class="item-card">
                <h3>${service.name}</h3>
                <div class="item-price">${service.price} ₽</div>
                <div class="item-controls">
                    <button onclick="addToCart('service', '${service.name}', ${service.price})">+</button>
                    <span id="count_${service.name}">0</span>
                    <button onclick="removeFromCart('service', '${service.name}', ${service.price})">-</button>
                </div>
            </div>
        `).join('');
    } catch (error) {
        console.error('Error loading services:', error);
    }
}

function addToCart(type, name, price) {
    const existing = cart.find(item => item.name === name && item.type === type);

    if (existing) {
        existing.quantity++;
    } else {
        cart.push({ type, name, price, quantity: 1 });
    }

    updateCartDisplay();
    updateItemCount(name, getItemCount(name));
}

function removeFromCart(type, name, price) {
    const index = cart.findIndex(item => item.name === name && item.type === type);

    if (index !== -1) {
        if (cart[index].quantity > 1) {
            cart[index].quantity--;
        } else {
            cart.splice(index, 1);
        }
    }

    updateCartDisplay();
    updateItemCount(name, getItemCount(name));
}

function getItemCount(name) {
    const item = cart.find(i => i.name === name);
    return item ? item.quantity : 0;
}

function updateItemCount(name, count) {
    const span = document.getElementById(`count_${name}`);
    if (span) span.textContent = count;
}

function updateCartDisplay() {
    const cartContainer = document.getElementById('cartItems');
    const cartCount = document.getElementById('cartCount');
    const cartTotal = document.getElementById('cartTotal');

    const total = cart.reduce((sum, item) => sum + (item.price * item.quantity), 0);
    cartTotal.textContent = total;
    cartCount.textContent = cart.length;

    if (cart.length === 0) {
        cartContainer.innerHTML = '<p>Корзина пуста</p>';
        return;
    }

    cartContainer.innerHTML = cart.map(item => `
        <div class="cart-item">
            <div>
                <strong>${item.name}</strong> (${item.type === 'bar' ? '🍺 Бар' : '💆 Услуга'})
            </div>
            <div>
                ${item.quantity} x ${item.price} ₽ = ${item.quantity * item.price} ₽
                <button onclick="removeFromCart('${item.type}', '${item.name}', ${item.price})" style="margin-left: 10px;">✖</button>
            </div>
        </div>
    `).join('');
}

async function createOrder() {
    if (cart.length === 0) {
        alert('Корзина пуста');
        return;
    }

    const items = cart.map(item => ({
        type: item.type,
        name: item.name,
        quantity: item.quantity,
        price: item.price
    }));

    try {
        const response = await fetch(`${API_URL}/orders/`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ room_id: parseInt(roomId), items })
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Failed to create order');
        }

        const order = await response.json();

        // Очищаем корзину
        cart = [];
        updateCartDisplay();

        // Переходим на страницу заказа
        localStorage.setItem('currentOrderId', order.order_id);
        window.location.href = `order.html?id=${order.order_id}`;

    } catch (error) {
        alert('Ошибка: ' + error.message);
    }
}

// Глобальная переменная для фильтра
let currentFilter = 'all';

async function loadOrders(filter = currentFilter) {
    currentFilter = filter;

    try {
        const response = await fetch(`${API_URL}/room/${roomId}/orders?limit=50`);
        const data = await response.json();

        let filteredOrders = data.orders;

        if (filter === 'active') {
            filteredOrders = data.orders.filter(o => o.is_active);
        } else if (filter === 'completed') {
            filteredOrders = data.orders.filter(o => !o.is_active);
        }

        const container = document.getElementById('ordersList');

        if (filteredOrders.length === 0) {
            container.innerHTML = '<div class="empty-state">📭 Нет заказов</div>';
            return;
        }

        container.innerHTML = filteredOrders.map(order => `
            <div class="order-card" onclick="viewOrder(${order.order_id})">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <div>
                        <strong>Заказ #${order.order_id}</strong>
                        <div class="order-date">${new Date(order.created_at).toLocaleString()}</div>
                    </div>
                    <div style="text-align: right;">
                        <div class="order-status status-${order.status}">${getStatusText(order.status)}</div>
                        <div class="order-price">${order.total_price} ₽</div>
                    </div>
                </div>
            </div>
        `).join('');

        // Обновляем активную кнопку фильтра
        document.querySelectorAll('.filter-btn').forEach(btn => {
            btn.classList.remove('active');
        });
        document.querySelector(`.filter-btn[onclick="loadOrders('${filter}')"]`).classList.add('active');

    } catch (error) {
        console.error('Error loading orders:', error);
    }
}

// Сохрани старую функцию для совместимости (или удали)
async function loadActiveOrders() {
    await loadOrders('active');
}

function viewOrder(orderId) {
    localStorage.setItem('currentOrderId', orderId);
    window.location.href = `order.html?id=${orderId}`;
}

function showTab(tabId) {
    document.querySelectorAll('.tab-content').forEach(tab => {
        tab.classList.remove('active');
    });
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('active');
    });

    document.getElementById(`${tabId}Tab`).classList.add('active');
    event.target.classList.add('active');

    if (tabId === 'orders') {
    loadOrders('all');
    }
}

function logout() {
    localStorage.clear();
    window.location.href = 'index.html';
}

// ============ СТРАНИЦА ЗАКАЗА ============
async function initOrderPage() {
    const urlParams = new URLSearchParams(window.location.search);
    const orderId = urlParams.get('id') || localStorage.getItem('currentOrderId');

    if (!orderId) {
        window.location.href = 'room.html';
        return;
    }

    document.getElementById('orderId').textContent = orderId;

    await loadOrderStatus(orderId);

    // Автообновление каждые 3 секунды
    if (statusInterval) clearInterval(statusInterval);
    statusInterval = setInterval(() => loadOrderStatus(orderId), 3000);
}

async function loadOrderStatus(orderId) {
    try {
        const response = await fetch(`${API_URL}/orders/${orderId}/status`);

        if (!response.ok) {
            throw new Error('Order not found');
        }

        const order = await response.json();

        updateStatusUI(order.status);
        updateOrderDetails(order);

        const cancelBtn = document.getElementById('cancelOrderBtn');
        if (order.can_cancel) {
            cancelBtn.style.display = 'block';
        } else {
            cancelBtn.style.display = 'none';
        }

        // Если заказ завершен, останавливаем автообновление
        if (order.status === 'completed') {
            if (statusInterval) clearInterval(statusInterval);
        }

    } catch (error) {
        console.error('Error loading order:', error);
    }
}

function updateStatusUI(status) {
    const steps = ['created', 'await', 'in_progress', 'completed'];
    const currentIndex = steps.indexOf(status);

    steps.forEach((step, index) => {
        const stepElement = document.querySelector(`.status-step[data-status="${step}"]`);
        if (stepElement) {
            if (index <= currentIndex) {
                stepElement.classList.add('active');
            } else {
                stepElement.classList.remove('active');
            }
        }
    });
}

function updateOrderDetails(order) {
    const container = document.getElementById('orderDetails');

    let barHtml = '';
    if (order.bar_items && order.bar_items.length > 0) {
        barHtml = `
            <h4>🍺 Заказ из бара:</h4>
            ${order.bar_items.map(item => `
                <div>${JSON.stringify(item.items)} (Статус: ${item.status})</div>
            `).join('')}
        `;
    }

    let serviceHtml = '';
    if (order.service_items && order.service_items.length > 0) {
        serviceHtml = `
            <h4>💆 Услуги:</h4>
            ${order.service_items.map(item => `
                <div>${item.name} - ${item.price} ₽ (Статус: ${item.status || 'pending'})</div>
            `).join('')}
        `;
    }

    container.innerHTML = `
        <div><strong>Номер комнаты:</strong> ${order.room_id}</div>
        <div><strong>Статус:</strong> ${getStatusText(order.status)}</div>
        <div><strong>Общая сумма:</strong> ${order.total_price} ₽</div>
        <div><strong>Создан:</strong> ${new Date(order.created_at).toLocaleString()}</div>
        ${barHtml}
        ${serviceHtml}
    `;
}

async function cancelOrder() {
    const orderId = document.getElementById('orderId').textContent;

    if (!confirm('Вы уверены, что хотите отменить заказ?')) return;

    try {
        const response = await fetch(`${API_URL}/orders/${orderId}`, {
            method: 'DELETE'
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail);
        }

        alert('Заказ успешно отменен');
        window.location.href = 'room.html';

    } catch (error) {
        alert('Ошибка: ' + error.message);
    }
}

function getStatusText(status) {
    const statusMap = {
        'created': 'Создан',
        'await': 'Принят в работу',
        'in_progress': 'Выполняется',
        'completed': 'Заказ выполнен'
    };
    return statusMap[status] || status;
}

function goBack() {
    window.location.href = 'room.html';
}

function goToRoom() {
    window.location.href = 'room.html';
}

function goToOrdersHistory() {
    window.location.href = 'room.html?tab=orders';
}

// Переключение на вкладку заказов если указано в URL
if (window.location.pathname.includes('room.html')) {
    const urlParams = new URLSearchParams(window.location.search);
    if (urlParams.get('tab') === 'orders') {
        setTimeout(() => {
            const ordersTab = document.querySelector('.tab-btn:last-child');
            if (ordersTab) ordersTab.click();
        }, 100);
    }
}

