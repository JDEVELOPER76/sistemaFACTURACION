document.addEventListener('DOMContentLoaded', () => {
    const API_URL = 'http://localhost:8000';
    let token = null;
    let userRole = null;

    // Views
    const loginView = document.getElementById('login-view');
    const adminView = document.getElementById('admin-view');
    const salesView = document.getElementById('sales-view');

    // Forms
    const loginForm = document.getElementById('login-form');
    const productForm = document.getElementById('product-form');
    const userForm = document.getElementById('user-form');
    const companyForm = document.getElementById('company-form');

    // Sections
    const productSection = document.getElementById('products-section');
    const salesSection = document.getElementById('sales-section');
    const userSection = document.getElementById('users-section');
    const companySection = document.getElementById('company-section');

    // --- LOGIN ---
    loginForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const username = document.getElementById('username').value;
        const password = document.getElementById('password').value;
        const loginError = document.getElementById('login-error');

        try {
            const response = await fetch(`${API_URL}/token`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
                body: `username=${username}&password=${password}`
            });

            if (!response.ok) {
                throw new Error('Invalid credentials');
            }

            const data = await response.json();
            token = data.access_token;

            // Decode token to get user role (simplified)
            const decodedToken = JSON.parse(atob(token.split('.')[1]));
            const userResponse = await fetch(`${API_URL}/usuarios`, {
                headers: { 'Authorization': `Bearer ${token}` }
            });
            if (userResponse.ok) {
                userRole = 'admin';
            } else {
                userRole = 'sales';
            }


            if (userRole === 'admin') {
                showAdminView();
            } else {
                showSalesView();
            }
            loginError.textContent = '';
        } catch (error) {
            loginError.textContent = error.message;
        }
    });

    // --- VIEWS ---
    function showAdminView() {
        loginView.classList.add('hidden');
        salesView.classList.add('hidden');
        adminView.classList.remove('hidden');
        loadProducts();
        loadSales();
        loadUsers();
        loadCompanyInfo();
    }

    function showSalesView() {
        loginView.classList.add('hidden');
        adminView.classList.add('hidden');
        salesView.classList.remove('hidden');
        loadSalesProducts();
    }

    function showLoginView() {
        loginView.classList.remove('hidden');
        adminView.classList.add('hidden');
        salesView.classList.add('hidden');
        token = null;
        userRole = null;
    }

    // --- ADMIN PANEL ---
    const navButtons = document.querySelectorAll('.nav-btn');
    navButtons.forEach(button => {
        button.addEventListener('click', () => {
            const targetId = button.dataset.target;
            document.querySelectorAll('main section').forEach(section => {
                section.classList.add('hidden');
            });
            document.getElementById(targetId).classList.remove('hidden');
        });
    });

    async function loadProducts() {
        const response = await fetch(`${API_URL}/productos`);
        const products = await response.json();
        const tableBody = document.querySelector('#products-table tbody');
        tableBody.innerHTML = '';
        products.forEach(p => {
            const row = document.createElement('tr');
            row.dataset.product = JSON.stringify(p);
            row.innerHTML = `
                <td>${p.nombre}</td>
                <td>${p.stock}</td>
                <td>${p.precio_1.toFixed(2)}</td>
                <td>
                    <button class="edit-product" data-id="${p.id}">Edit</button>
                    <button class="delete-product" data-id="${p.id}">Delete</button>
                </td>
            `;
            tableBody.appendChild(row);
        });
    }

    productForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const id = document.getElementById('product-id').value;
        const productData = {
            nombre: document.getElementById('product-name').value,
            descripcion: document.getElementById('product-desc').value,
            stock: parseInt(document.getElementById('product-stock').value),
            precio_1: parseFloat(document.getElementById('product-price1').value),
            precio_2: parseFloat(document.getElementById('product-price2').value),
            precio_3: parseFloat(document.getElementById('product-price3').value),
        };

        const method = id ? 'PUT' : 'POST';
        const url = id ? `${API_URL}/productos/${id}` : `${API_URL}/productos`;

        await fetch(url, {
            method: method,
            headers: { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' },
            body: JSON.stringify(productData)
        });
        productForm.reset();
        document.getElementById('product-id').value = '';
        loadProducts();
    });

    document.getElementById('products-table').addEventListener('click', async (e) => {
        if (e.target.classList.contains('edit-product')) {
            const row = e.target.closest('tr');
            const product = JSON.parse(row.dataset.product);
            document.getElementById('product-id').value = product.id;
            document.getElementById('product-name').value = product.nombre;
            document.getElementById('product-desc').value = product.descripcion;
            document.getElementById('product-stock').value = product.stock;
            document.getElementById('product-price1').value = product.precio_1;
            document.getElementById('product-price2').value = product.precio_2;
            document.getElementById('product-price3').value = product.precio_3;
        } else if (e.target.classList.contains('delete-product')) {
            const id = e.target.dataset.id;
            await fetch(`${API_URL}/productos/${id}`, {
                method: 'DELETE',
                headers: { 'Authorization': `Bearer ${token}` }
            });
            loadProducts();
        }
    });

    async function loadSales() {
        const response = await fetch(`${API_URL}/ventas`, {
            headers: { 'Authorization': `Bearer ${token}` }
        });
        const sales = await response.json();
        const tableBody = document.querySelector('#sales-table tbody');
        tableBody.innerHTML = '';
        sales.forEach(s => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>${new Date(s.fecha).toLocaleString()}</td>
                <td>$${s.total.toFixed(2)}</td>
                <td>${s.productos}</td>
            `;
            tableBody.appendChild(row);
        });
    }

    async function loadUsers() {
        const response = await fetch(`${API_URL}/usuarios`, {
            headers: { 'Authorization': `Bearer ${token}` }
        });
        const users = await response.json();
        const listBody = document.getElementById('users-list-body');
        listBody.innerHTML = '';
        users.forEach(u => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>${u.username}</td>
                <td><button class="delete-user" data-username="${u.username}">Delete</button></td>
            `;
            listBody.appendChild(row);
        });
    }

    userForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const userData = {
            username: document.getElementById('new-username').value,
            password: document.getElementById('new-password').value,
            role: 'sales'
        };
        await fetch(`${API_URL}/usuarios`, {
            method: 'POST',
            headers: { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' },
            body: JSON.stringify(userData)
        });
        userForm.reset();
        loadUsers();
    });

    document.getElementById('users-table').addEventListener('click', async (e) => {
        if (e.target.classList.contains('delete-user')) {
            const username = e.target.dataset.username;
            await fetch(`${API_URL}/usuarios/${username}`, {
                method: 'DELETE',
                headers: { 'Authorization': `Bearer ${token}` }
            });
            loadUsers();
        }
    });

    async function loadCompanyInfo() {
        const response = await fetch(`${API_URL}/empresa`);
        const company = await response.json();
        document.getElementById('company-name').value = company.nombre;
        document.getElementById('company-address').value = company.direccion;
        document.getElementById('company-phone').value = company.telefono;
        document.getElementById('company-email').value = company.email;
    }

    companyForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const companyData = {
            nombre: document.getElementById('company-name').value,
            direccion: document.getElementById('company-address').value,
            telefono: document.getElementById('company-phone').value,
            email: document.getElementById('company-email').value
        };
        await fetch(`${API_URL}/empresa`, {
            method: 'PUT',
            headers: { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' },
            body: JSON.stringify(companyData)
        });
        alert('Company info updated!');
    });


    // --- SALES VIEW ---
    async function loadSalesProducts() {
        const response = await fetch(`${API_URL}/productos`, {
            headers: { 'Authorization': `Bearer ${token}` }
        });
        const products = await response.json();
        const tableBody = document.querySelector('#sales-products-table tbody');
        tableBody.innerHTML = '';
        products.forEach(p => {
            const row = document.createElement('tr');
            row.dataset.product = JSON.stringify(p);
            row.innerHTML = `
                <td>${p.nombre}</td>
                <td>${p.precio_1}</td>
                <td>${p.stock}</td>
            `;
            row.addEventListener('click', () => addProductToSale(p));
            tableBody.appendChild(row);
        });
    }

    let currentSale = [];
    function addProductToSale(product) {
        const priceType = document.querySelector('input[name="price-type"]:checked').value;
        const price = product[priceType];

        const existingItem = currentSale.find(item => item.id === product.id && item.price === price);

        if (existingItem) {
            existingItem.quantity++;
        } else {
            currentSale.push({ ...product, price: price, quantity: 1, priceType: priceType });
        }
        renderCurrentSale();
    }

    function renderCurrentSale() {
        const saleItems = document.getElementById('sale-items');
        saleItems.innerHTML = '';
        let total = 0;

        currentSale.forEach(item => {
            const li = document.createElement('li');
            const subtotal = item.price * item.quantity;
            li.textContent = `${item.nombre} x ${item.quantity} - $${subtotal.toFixed(2)}`;
            saleItems.appendChild(li);
            total += subtotal;
        });

        document.getElementById('sale-total').textContent = `$${total.toFixed(2)}`;
    }

    document.getElementById('clear-sale-btn').addEventListener('click', () => {
        currentSale = [];
        renderCurrentSale();
    });

    document.getElementById('finalize-sale-btn').addEventListener('click', async () => {
        const total = currentSale.reduce((sum, item) => sum + item.price * item.quantity, 0);
        const saleData = {
            productos: currentSale.map(p => ({
                nombre: p.nombre,
                cantidad: p.quantity,
                precio: p.price,
                subtotal: p.price * p.quantity,
            })),
            total: total,
            tipo_precio: document.querySelector('input[name="price-type"]:checked').value.replace('precio_', 'Venta ')
        };

        await fetch(`${API_URL}/ventas`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(saleData)
        });

        currentSale = [];
        renderCurrentSale();
        loadSalesProducts();
    });

    // Logout
    document.getElementById('logout-btn').addEventListener('click', showLoginView);
    document.getElementById('sales-logout-btn').addEventListener('click', showLoginView);
});