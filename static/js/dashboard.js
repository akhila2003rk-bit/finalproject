// Check authentication
const token = localStorage.getItem('token');
const user = JSON.parse(localStorage.getItem('user') || '{}');

if (!token || !user.id) {
    window.location.href = '/login.html';
}

// Logout function
function performLogout() {
    try {
        localStorage.removeItem('token');
        localStorage.removeItem('user');
        sessionStorage.clear();
    } catch (e) {
        console.log('Storage clear error:', e);
    }
    // Use location instead of window.location
    setTimeout(() => {
        location.href = '/';
    }, 100);
}

// API Base URL
const API_BASE = '/api';

// API utility function
async function apiCall(endpoint, options = {}) {
    const headers = {
        'Authorization': `Bearer ${token}`,
        'Content-Type': 'application/json',
        ...options.headers
    };

    console.log('API Call:', endpoint, options.method || 'GET');

    const response = await fetch(`${API_BASE}${endpoint}`, {
        ...options,
        headers
    });

    console.log('API Response:', response.status, endpoint);

    if (response.status === 401) {
        localStorage.clear();
        window.location.href = '/login.html';
        return null;
    }

    if (!response.ok) {
        let errorMessage = 'Request failed';
        try {
            const error = await response.json();
            errorMessage = error.detail || errorMessage;
        } catch (e) {
            // Response is not JSON, use status text
            errorMessage = response.statusText || errorMessage;
        }
        throw new Error(errorMessage);
    }

    // Handle empty responses (204 No Content)
    if (response.status === 204) {
        return null;
    }

    const contentType = response.headers.get('content-type') || '';
    if (contentType.includes('application/json')) {
        return response.json();
    }
    return response.text();
}

// Toast notification
function showToast(message, type = 'success') {
    const toast = document.createElement('div');
    toast.className = `toast toast-${type} show`;
    toast.textContent = message;
    document.body.appendChild(toast);
    
    setTimeout(() => {
        toast.classList.remove('show');
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

// Initialize dashboard
document.addEventListener('DOMContentLoaded', async () => {
    console.log('Dashboard loaded, user:', user);
    
    // Update user greeting
    const userName = document.getElementById('user-name');
    if (userName) {
        userName.textContent = user.full_name || user.username || 'User';
    }

    // Show appropriate view
    if (user.is_provider) {
        console.log('Loading provider dashboard');
        showProviderView();
        await loadProviderDashboard();
    } else {
        console.log('Loading customer dashboard');
        showCustomerView();
        await loadCustomerDashboard();
    }

    // Setup event listeners
    setupEventListeners();
    console.log('Dashboard initialization complete');
});

// Show/hide views
function showCustomerView() {
    document.getElementById('customer-dashboard').style.display = 'block';
    document.getElementById('provider-dashboard').style.display = 'none';
}

function showProviderView() {
    document.getElementById('customer-dashboard').style.display = 'none';
    document.getElementById('provider-dashboard').style.display = 'block';
}

// ============= CUSTOMER DASHBOARD =============

async function loadCustomerDashboard() {
    await loadServices();
    await loadMyAppointments();
}

// Load services for browsing
let allServices = [];

async function loadServices() {
    try {
        const services = await apiCall('/services/?active_only=true');
        allServices = services || [];
        displayServices(services || []);
        populateCategories(services || []);
    } catch (error) {
        console.error('Failed to load services:', error);
        showToast('Failed to load services: ' + error.message, 'error');
        displayServices([]);
    }
}

function displayServices(services) {
    const container = document.getElementById('services-list');
    
    if (services.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-inbox"></i>
                <p>No services available at the moment.</p>
            </div>
        `;
        return;
    }

    container.innerHTML = services.map(service => `
        <div class="service-card" onclick="openBookingModal(${service.id})">
            <div class="service-header">
                <h3>${service.name}</h3>
                <span class="service-badge">${service.category}</span>
            </div>
            <div class="service-meta">
                <span><i class="fas fa-clock"></i> ${service.duration_minutes} min</span>
                <span><i class="fas fa-user"></i> ${service.provider?.full_name || 'Provider'}</span>
            </div>
            <p class="service-description">${service.description || 'No description available'}</p>
            <div class="service-footer">
                <span class="service-price">$${service.price}</span>
                <button class="btn btn-primary btn-small" onclick="event.stopPropagation(); openBookingModal(${service.id})">
                    Book Now
                </button>
            </div>
        </div>
    `).join('');
}

function populateCategories(services) {
    const categories = [...new Set(services.map(s => s.category).filter(Boolean))];
    const select = document.getElementById('category-filter');
    select.innerHTML = '<option value="">All Categories</option>' +
        categories.map(cat => `<option value="${cat}">${cat}</option>`).join('');
}

// Filter services
document.addEventListener('DOMContentLoaded', () => {
    const categoryFilter = document.getElementById('category-filter');
    const searchBtn = document.getElementById('search-services-btn');

    if (categoryFilter) {
        categoryFilter.addEventListener('change', filterServices);
    }
    if (searchBtn) {
        searchBtn.addEventListener('click', filterServices);
    }
});

function filterServices() {
    const category = document.getElementById('category-filter')?.value || '';
    const providerId = document.getElementById('provider-filter')?.value || '';
    
    const filtered = allServices.filter(service => {
        const matchCategory = !category || service.category === category;
        const matchProvider = !providerId || service.provider_id === parseInt(providerId);
        return matchCategory && matchProvider;
    });
    
    displayServices(filtered);
}

// Load customer appointments
async function loadMyAppointments() {
    try {
        const appointments = await apiCall('/appointments/my-appointments');
        displayCustomerAppointments(appointments);
    } catch (error) {
        showToast('Failed to load appointments: ' + error.message, 'error');
    }
}

function displayCustomerAppointments(appointments) {
    const container = document.getElementById('my-appointments-list');
    
    if (appointments.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-calendar-alt"></i>
                <p>You don't have any appointments yet.</p>
            </div>
        `;
        return;
    }

    container.innerHTML = appointments.map(apt => `
        <div class="appointment-card">
            <div class="appointment-header">
                <h4>${apt.service?.name || 'Service'}</h4>
                <span class="badge badge-${getStatusBadgeClass(apt.status)}">${apt.status}</span>
            </div>
            <div class="appointment-details">
                <div class="appointment-detail">
                    <i class="fas fa-calendar"></i>
                    <span>${formatDate(apt.start_time)}</span>
                </div>
                <div class="appointment-detail">
                    <i class="fas fa-clock"></i>
                    <span>${formatTime(apt.start_time)} - ${formatTime(apt.end_time)}</span>
                </div>
                <div class="appointment-detail">
                    <i class="fas fa-user"></i>
                    <span>${apt.provider?.full_name || 'Provider'}</span>
                </div>
                ${apt.notes ? `
                    <div class="appointment-detail">
                        <i class="fas fa-sticky-note"></i>
                        <span>${apt.notes}</span>
                    </div>
                ` : ''}
            </div>
            ${apt.status === 'confirmed' ? `
                <div class="appointment-actions">
                    <button class="btn btn-danger btn-small" onclick="cancelAppointment(${apt.id})">
                        <i class="fas fa-times"></i> Cancel
                    </button>
                </div>
            ` : ''}
        </div>
    `).join('');
}

// Cancel appointment
async function cancelAppointment(appointmentId) {
    if (!confirm('Are you sure you want to cancel this appointment?')) return;
    
    try {
        await apiCall(`/appointments/${appointmentId}`, { method: 'DELETE' });
        showToast('Appointment cancelled successfully', 'success');
        await loadMyAppointments();
    } catch (error) {
        showToast('Failed to cancel appointment: ' + error.message, 'error');
    }
}

// ============= PROVIDER DASHBOARD =============

async function loadProviderDashboard() {
    console.log('Loading provider dashboard...');
    await loadMyServices();
    await loadMyTimeSlots();
    await loadProviderAppointments();
    console.log('Provider dashboard loaded');
}

// Load provider's time slots
async function loadMyTimeSlots() {
    try {
        const slots = await apiCall('/timeslots/my-slots');
        displayMyTimeSlots(slots || []);
    } catch (error) {
        console.error('Failed to load time slots:', error);
        showToast('Failed to load time slots: ' + error.message, 'error');
        displayMyTimeSlots([]);
    }
}

function displayMyTimeSlots(slots) {
    const container = document.getElementById('provider-slots-list');
    
    if (slots.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-clock"></i>
                <p>No time slots created yet. Click "Add Slot" to create your availability!</p>
            </div>
        `;
        return;
    }

    container.innerHTML = slots.map(slot => `
        <div class="slot-item">
            <div class="slot-info">
                <div><i class="fas fa-calendar"></i> ${formatDate(slot.start_time)}</div>
                <div><i class="fas fa-clock"></i> ${formatTime(slot.start_time)} - ${formatTime(slot.end_time)}</div>
                <div><span class="badge badge-${slot.is_booked ? 'danger' : 'success'}">${slot.is_booked ? 'Booked' : 'Available'}</span></div>
            </div>
            ${!slot.is_booked ? `
                <button class="btn btn-danger btn-small" onclick="deleteTimeSlot(${slot.id})">
                    <i class="fas fa-trash"></i> Delete
                </button>
            ` : ''}
        </div>
    `).join('');
}

// Load provider's services
async function loadMyServices() {
    try {
        const services = await apiCall('/services/my-services');
        displayMyServices(services || []);
    } catch (error) {
        console.error('Failed to load my services:', error);
        showToast('Failed to load services: ' + error.message, 'error');
        displayMyServices([]);
    }
}

function displayMyServices(services) {
    const container = document.getElementById('provider-services-list');
    
    if (services.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-briefcase"></i>
                <p>You haven't created any services yet. Click "Add Service" to get started!</p>
            </div>
        `;
        return;
    }

    container.innerHTML = services.map(service => `
        <div class="service-card">
            <div class="service-header">
                <h3>${service.name}</h3>
                <span class="badge badge-${service.is_active ? 'success' : 'danger'}">
                    ${service.is_active ? 'Active' : 'Inactive'}
                </span>
            </div>
            <div class="service-meta">
                <span><i class="fas fa-clock"></i> ${service.duration_minutes} min</span>
                <span><i class="fas fa-tag"></i> ${service.category}</span>
            </div>
            <p class="service-description">${service.description || 'No description'}</p>
            <div class="service-footer">
                <span class="service-price">$${service.price}</span>
                <div class="service-actions">
                    <button class="btn btn-primary btn-small" onclick="editService(${service.id})">
                        <i class="fas fa-edit"></i> Edit
                    </button>
                    <button class="btn btn-danger btn-icon" onclick="deleteService(${service.id})">
                        <i class="fas fa-trash"></i>
                    </button>
                </div>
            </div>
        </div>
    `).join('');
}

// Load provider appointments
async function loadProviderAppointments() {
    try {
        const appointments = await apiCall('/appointments/provider-appointments');
        displayProviderAppointments(appointments);
    } catch (error) {
        showToast('Failed to load appointments: ' + error.message, 'error');
    }
}

function displayProviderAppointments(appointments) {
    const container = document.getElementById('provider-appointments-list');
    
    if (appointments.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-calendar-check"></i>
                <p>No appointments scheduled.</p>
            </div>
        `;
        return;
    }

    container.innerHTML = appointments.map(apt => `
        <div class="appointment-card">
            <div class="appointment-header">
                <h4>${apt.service?.name || 'Service'}</h4>
                <span class="badge badge-${getStatusBadgeClass(apt.status)}">${apt.status}</span>
            </div>
            <div class="appointment-details">
                <div class="appointment-detail">
                    <i class="fas fa-user"></i>
                    <span>${apt.customer?.full_name || apt.customer?.email}</span>
                </div>
                <div class="appointment-detail">
                    <i class="fas fa-calendar"></i>
                    <span>${formatDate(apt.start_time)}</span>
                </div>
                <div class="appointment-detail">
                    <i class="fas fa-clock"></i>
                    <span>${formatTime(apt.start_time)} - ${formatTime(apt.end_time)}</span>
                </div>
                ${apt.notes ? `
                    <div class="appointment-detail">
                        <i class="fas fa-sticky-note"></i>
                        <span>${apt.notes}</span>
                    </div>
                ` : ''}
            </div>
            ${apt.status === 'confirmed' ? `
                <div class="appointment-actions">
                    <button class="btn btn-danger btn-small" onclick="cancelProviderAppointment(${apt.id})">
                        <i class="fas fa-times"></i> Cancel
                    </button>
                </div>
            ` : ''}
        </div>
    `).join('');
}

async function cancelProviderAppointment(appointmentId) {
    if (!confirm('Are you sure you want to cancel this appointment?')) return;
    
    try {
        await apiCall(`/appointments/${appointmentId}`, { method: 'DELETE' });
        showToast('Appointment cancelled successfully', 'success');
        await loadProviderAppointments();
    } catch (error) {
        showToast('Failed to cancel appointment: ' + error.message, 'error');
    }
}

// ============= SERVICE MANAGEMENT =============

let editingServiceId = null;

function openServiceModal(serviceId = null) {
    editingServiceId = serviceId;
    const modal = document.getElementById('service-modal');
    const form = document.getElementById('service-form');
    form.reset();
    
    if (serviceId) {
        // Edit mode - load service data
        loadServiceForEdit(serviceId);
        document.querySelector('#service-modal .modal-header h2').innerHTML = 
            '<i class="fas fa-edit"></i> Edit Service';
    } else {
        // Create mode
        document.querySelector('#service-modal .modal-header h2').innerHTML = 
            '<i class="fas fa-plus"></i> Add New Service';
    }
    
    modal.classList.add('show');
}

async function loadServiceForEdit(serviceId) {
    try {
        const services = await apiCall('/services/my-services');
        const service = services.find(s => s.id === serviceId);
        
        if (service) {
            document.getElementById('service-name').value = service.name;
            document.getElementById('service-category').value = service.category;
            document.getElementById('service-description').value = service.description || '';
            document.getElementById('service-duration').value = service.duration_minutes;
            document.getElementById('service-price').value = service.price;
        }
    } catch (error) {
        showToast('Failed to load service: ' + error.message, 'error');
    }
}

function closeServiceModal() {
    document.getElementById('service-modal').classList.remove('show');
    editingServiceId = null;
}

// Handle service form submission
document.getElementById('service-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const serviceData = {
        name: document.getElementById('service-name').value,
        category: document.getElementById('service-category').value,
        description: document.getElementById('service-description').value,
        duration_minutes: parseInt(document.getElementById('service-duration').value),
        price: parseFloat(document.getElementById('service-price').value),
        is_active: true
    };
    
    try {
        if (editingServiceId) {
            await apiCall(`/services/${editingServiceId}`, {
                method: 'PATCH',
                body: JSON.stringify(serviceData)
            });
            showToast('Service updated successfully', 'success');
        } else {
            await apiCall('/services/', {
                method: 'POST',
                body: JSON.stringify(serviceData)
            });
            showToast('Service created successfully', 'success');
        }
        
        closeServiceModal();
        await loadMyServices();
    } catch (error) {
        showToast('Failed to save service: ' + error.message, 'error');
    }
});

function editService(serviceId) {
    openServiceModal(serviceId);
}

async function deleteService(serviceId) {
    if (!confirm('Are you sure you want to delete this service?')) return;
    
    try {
        console.log('Deleting service id:', serviceId);
        await apiCall(`/services/${serviceId}`, { method: 'DELETE' });
        showToast('Service deleted successfully', 'success');
        await loadMyServices();
    } catch (error) {
        console.error('Delete service failed:', error);
        // If not found, refresh list in case of stale UI
        if ((error.message || '').toLowerCase().includes('not found')) {
            await loadMyServices();
            showToast('Service was not found. List refreshed.', 'warning');
            return;
        }
        showToast('Failed to delete service: ' + error.message, 'error');
    }
}

// ============= BOOKING MODAL =============

let selectedServiceForBooking = null;

async function openBookingModal(serviceId) {
    selectedServiceForBooking = serviceId;
    const modal = document.getElementById('booking-modal');
    
    try {
        // Load service details
        const services = await apiCall('/services/');
        const service = services.find(s => s.id === serviceId);
        
        if (service) {
            document.getElementById('booking-service-name').textContent = service.name;
            document.getElementById('booking-service-details').textContent = 
                `${service.duration_minutes} min • $${service.price} • ${service.category}`;
            // Set hidden fields for submission
            const svcIdInput = document.getElementById('booking-service-id');
            if (svcIdInput) svcIdInput.value = service.id;
            const provIdInput = document.getElementById('booking-provider-id');
            if (provIdInput) provIdInput.value = service.provider_id;
            
            // Load available time slots for this provider
            await loadAvailableSlots(service.provider_id, service.duration_minutes);
        }
        
        modal.classList.add('show');
    } catch (error) {
        showToast('Failed to load service details: ' + error.message, 'error');
    }
}

async function loadAvailableSlots(providerId, duration) {
    try {
        const slots = await apiCall(`/timeslots/?provider_id=${providerId}&available_only=true`);
        const slotSelect = document.getElementById('booking-slot');
        
        if (slots.length === 0) {
            slotSelect.innerHTML = '<option value="">No available slots</option>';
            return;
        }
        
        slotSelect.innerHTML = '<option value="">Select a time slot</option>' +
            slots.map(slot => `
                <option value="${slot.id}">
                    ${formatDate(slot.start_time)} at ${formatTime(slot.start_time)}
                </option>
            `).join('');
    } catch (error) {
        showToast('Failed to load available slots: ' + error.message, 'error');
    }
}

function closeBookingModal() {
    document.getElementById('booking-modal').classList.remove('show');
    selectedServiceForBooking = null;
}

// Handle booking form submission
document.getElementById('booking-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const slotId = document.getElementById('booking-slot').value;
    const notes = document.getElementById('booking-notes').value;
    const serviceId = document.getElementById('booking-service-id')?.value || selectedServiceForBooking;
    const providerId = document.getElementById('booking-provider-id')?.value;
    
    if (!slotId) {
        showToast('Please select a time slot', 'error');
        return;
    }
    if (!serviceId || !providerId) {
        showToast('Missing service or provider. Please retry.', 'error');
        return;
    }
    
    try {
        await apiCall('/appointments/', {
            method: 'POST',
            body: JSON.stringify({
                time_slot_id: parseInt(slotId),
                service_id: parseInt(serviceId),
                provider_id: parseInt(providerId),
                notes
            })
        });
        
        showToast('Appointment booked successfully!', 'success');
        closeBookingModal();
        await loadMyAppointments();
    } catch (error) {
        showToast('Failed to book appointment: ' + error.message, 'error');
    }
});

// ============= UTILITY FUNCTIONS =============

function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', { 
        weekday: 'short', 
        year: 'numeric', 
        month: 'short', 
        day: 'numeric' 
    });
}

function formatTime(dateString) {
    const date = new Date(dateString);
    return date.toLocaleTimeString('en-US', { 
        hour: '2-digit', 
        minute: '2-digit' 
    });
}

function getStatusBadgeClass(status) {
    const statusMap = {
        'confirmed': 'success',
        'cancelled': 'danger',
        'completed': 'success',
        'pending': 'warning'
    };
    return statusMap[status] || 'warning';
}

// ============= TIME SLOT MANAGEMENT =============

function openTimeSlotModal() {
    const modal = document.getElementById('slot-modal');
    const form = document.getElementById('slot-form');
    form.reset();
    
    // Set default start time to tomorrow at 9 AM
    const tomorrow = new Date();
    tomorrow.setDate(tomorrow.getDate() + 1);
    tomorrow.setHours(9, 0, 0, 0);
    document.getElementById('slot-start').value = tomorrow.toISOString().slice(0, 16);
    
    // Set default end time to tomorrow at 10 AM
    const endTime = new Date(tomorrow);
    endTime.setHours(10, 0, 0, 0);
    document.getElementById('slot-end').value = endTime.toISOString().slice(0, 16);
    
    modal.classList.add('show');
}

function closeTimeSlotModal() {
    document.getElementById('slot-modal').classList.remove('show');
}

// Handle time slot form submission
document.getElementById('slot-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const slotData = {
        start_time: document.getElementById('slot-start').value,
        end_time: document.getElementById('slot-end').value
    };
    
    try {
        await apiCall('/timeslots/', {
            method: 'POST',
            body: JSON.stringify(slotData)
        });
        showToast('Time slot created successfully!', 'success');
        closeTimeSlotModal();
        await loadMyTimeSlots();
    } catch (error) {
        showToast('Failed to create time slot: ' + error.message, 'error');
    }
});

async function deleteTimeSlot(slotId) {
    if (!confirm('Are you sure you want to delete this time slot?')) return;
    
    try {
        await apiCall(`/timeslots/${slotId}`, { method: 'DELETE' });
        showToast('Time slot deleted successfully', 'success');
        await loadMyTimeSlots();
    } catch (error) {
        showToast('Failed to delete time slot: ' + error.message, 'error');
    }
}

// Setup event listeners
function setupEventListeners() {
    // Add Service button
    const addServiceBtn = document.getElementById('add-service-btn');
    if (addServiceBtn) {
        addServiceBtn.addEventListener('click', () => openServiceModal());
    }

    // Add Time Slot button
    const addSlotBtn = document.getElementById('add-slot-btn');
    if (addSlotBtn) {
        addSlotBtn.addEventListener('click', () => openTimeSlotModal());
    }

    // Modal close buttons
    document.querySelectorAll('.modal-close').forEach(btn => {
        btn.addEventListener('click', function() {
            this.closest('.modal').classList.remove('show');
        });
    });

    // Close modal on background click
    document.querySelectorAll('.modal').forEach(modal => {
        modal.addEventListener('click', function(e) {
            if (e.target === this) {
                this.classList.remove('show');
            }
        });
    });
}
