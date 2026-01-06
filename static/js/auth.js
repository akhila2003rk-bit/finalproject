// Authentication and common utilities

const API_BASE = '/api';

// Toast notification
function showToast(message, type = 'info') {
    const toast = document.getElementById('toast');
    toast.textContent = message;
    toast.className = `toast show ${type}`;
    setTimeout(() => {
        toast.className = 'toast';
    }, 4000);
}

// Loader
function showLoader() {
    document.getElementById('loader').classList.remove('hidden');
}

function hideLoader() {
    document.getElementById('loader').classList.add('hidden');
}

// API calls
async function apiCall(endpoint, options = {}) {
    const headers = {
        'Content-Type': 'application/json',
        ...options.headers
    };

    const token = localStorage.getItem('authToken');
    if (token) {
        headers['Authorization'] = `Bearer ${token}`;
    }

    try {
        const response = await fetch(`${API_BASE}${endpoint}`, {
            ...options,
            headers
        });

        if (!response.ok) {
            let errorMessage = 'An error occurred';
            try {
                const error = await response.json();
                errorMessage = error.detail || errorMessage;
            } catch (e) {
                // Response is not JSON, use status text
                errorMessage = response.statusText || errorMessage;
            }
            throw new Error(errorMessage);
        }

        return response.json();
    } catch (error) {
        throw error;
    }
}

// Login page
if (document.getElementById('login-form')) {
    document.getElementById('login-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const formData = new FormData(e.target);
        showLoader();

        try {
            const response = await fetch(`${API_BASE}/auth/login`, {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail || 'Login failed');
            }

            const data = await response.json();
            
            // Store token and user data
            localStorage.setItem('token', data.access_token);
            localStorage.setItem('user', JSON.stringify({
                id: data.user_id,
                username: data.username,
                email: data.email,
                full_name: data.full_name,
                is_provider: data.is_provider
            }));
            
            showToast('Login successful! Redirecting...', 'success');
            
            setTimeout(() => {
                window.location.href = '/dashboard.html';
            }, 500);
        } catch (error) {
            hideLoader();
            showToast(error.message, 'error');
        }
    });
}

// Register page
if (document.getElementById('register-form')) {
    // Account type toggle
    const toggleButtons = document.querySelectorAll('.toggle-btn');
    const isProviderInput = document.getElementById('is_provider');
    
    // Check URL for type parameter
    const urlParams = new URLSearchParams(window.location.search);
    const accountType = urlParams.get('type');
    
    if (accountType === 'provider') {
        toggleButtons.forEach(btn => {
            if (btn.dataset.type === 'provider') {
                btn.classList.add('active');
                isProviderInput.value = 'true';
            } else {
                btn.classList.remove('active');
            }
        });
    }
    
    toggleButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            toggleButtons.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            isProviderInput.value = btn.dataset.type === 'provider' ? 'true' : 'false';
        });
    });

    // Register form submission
    document.getElementById('register-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const formData = new FormData(e.target);
        const data = {
            username: formData.get('username'),
            email: formData.get('email'),
            password: formData.get('password'),
            is_provider: formData.get('is_provider') === 'true',
            full_name: formData.get('full_name') || null,
            phone: formData.get('phone') || null
        };

        showLoader();

        try {
            await apiCall('/auth/signup', {
                method: 'POST',
                body: JSON.stringify(data)
            });

            showToast('Registration successful! Redirecting to login...', 'success');
            
            setTimeout(() => {
                window.location.href = '/login.html';
            }, 1500);
        } catch (error) {
            hideLoader();
            showToast(error.message, 'error');
        }
    });
}

// Main page smooth scroll
if (document.querySelector('.nav-links')) {
    document.querySelectorAll('.nav-links a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });
}
