// Rich Store - Main JavaScript

// Navbar scroll effect
window.addEventListener('scroll', function() {
    const navbar = document.querySelector('.navbar');
    if (window.scrollY > 50) {
        navbar.classList.add('scrolled');
    } else {
        navbar.classList.remove('scrolled');
    }
});

// Mobile menu toggle
const mobileMenuBtn = document.querySelector('.mobile-menu-btn');
const navLinks = document.querySelector('.nav-links');

if (mobileMenuBtn) {
    mobileMenuBtn.addEventListener('click', function() {
        navLinks.classList.toggle('active');
        mobileMenuBtn.classList.toggle('active');
    });
}

// Cart functionality
let cart = JSON.parse(localStorage.getItem('richStoreCart')) || [];

function updateCartCount() {
    const cartCounts = document.querySelectorAll('.cart-count');
    const totalItems = cart.reduce((sum, item) => sum + item.quantity, 0);
    cartCounts.forEach(count => {
        count.textContent = totalItems;
        if (totalItems > 0) {
            count.style.display = 'flex';
        } else {
            count.style.display = 'none';
        }
    });
}

function addToCart(product) {
    const existingItem = cart.find(item => item.id === product.id && item.size === product.size);
    
    if (existingItem) {
        existingItem.quantity += 1;
    } else {
        cart.push({
            ...product,
            quantity: 1
        });
    }
    
    localStorage.setItem('richStoreCart', JSON.stringify(cart));
    updateCartCount();
    showNotification('Mahsulot savatga qo\'shildi!');
}

function removeFromCart(productId, size) {
    cart = cart.filter(item => !(item.id === productId && item.size === size));
    localStorage.setItem('richStoreCart', JSON.stringify(cart));
    updateCartCount();
    if (typeof renderCart === 'function') {
        renderCart();
    }
}

function updateQuantity(productId, size, newQuantity) {
    const item = cart.find(item => item.id === productId && item.size === size);
    if (item) {
        item.quantity = Math.max(1, newQuantity);
        localStorage.setItem('richStoreCart', JSON.stringify(cart));
        updateCartCount();
        if (typeof renderCart === 'function') {
            renderCart();
        }
    }
}

// Notification system
function showNotification(message, type = 'success') {
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    notification.innerHTML = `
        <div class="notification-content">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"></path>
                <polyline points="22 4 12 14.01 9 11.01"></polyline>
            </svg>
            <span>${message}</span>
        </div>
    `;
    
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.classList.add('show');
    }, 100);
    
    setTimeout(() => {
        notification.classList.remove('show');
        setTimeout(() => {
            notification.remove();
        }, 300);
    }, 3000);
}

// Wishlist functionality
let wishlist = JSON.parse(localStorage.getItem('richStoreWishlist')) || [];

function toggleWishlist(productId) {
    const wishlistBtn = document.querySelector(`[data-product-id="${productId}"]`);
    
    if (wishlist.includes(productId)) {
        wishlist = wishlist.filter(id => id !== productId);
        if (wishlistBtn) wishlistBtn.classList.remove('active');
        showNotification('Sevimlilardan o\'chirildi');
    } else {
        wishlist.push(productId);
        if (wishlistBtn) wishlistBtn.classList.add('active');
        showNotification('Sevimlilarga qo\'shildi', 'success');
    }
    
    localStorage.setItem('richStoreWishlist', JSON.stringify(wishlist));
}

// Initialize wishlist buttons
document.addEventListener('DOMContentLoaded', function() {
    updateCartCount();
    
    // Set active wishlist buttons
    document.querySelectorAll('.wishlist-btn').forEach(btn => {
        const productId = btn.dataset.productId;
        if (wishlist.includes(productId)) {
            btn.classList.add('active');
        }
        
        btn.addEventListener('click', function(e) {
            if (btn.closest('form')) {
                return;
            }
            e.preventDefault();
            e.stopPropagation();
            toggleWishlist(productId);
        });
    });
    
    // Smooth scroll for anchor links
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            const href = this.getAttribute('href');
            if (href !== '#' && href !== '#search') {
                e.preventDefault();
                const target = document.querySelector(href);
                if (target) {
                    target.scrollIntoView({
                        behavior: 'smooth',
                        block: 'start'
                    });
                }
            }
        });
    });
    
    // Animate elements on scroll
    const observerOptions = {
        threshold: 0.1,
        rootMargin: '0px 0px -100px 0px'
    };
    
    const observer = new IntersectionObserver(function(entries) {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('fade-in');
                observer.unobserve(entry.target);
            }
        });
    }, observerOptions);
    
    document.querySelectorAll('.product-card, .category-card').forEach(el => {
        observer.observe(el);
    });
});

// Image zoom effect for product detail page
function initImageZoom() {
    const mainImage = document.querySelector('.main-product-image img');
    const zoomContainer = document.querySelector('.main-product-image');
    
    if (!mainImage || !zoomContainer) return;
    
    zoomContainer.addEventListener('mousemove', function(e) {
        const rect = this.getBoundingClientRect();
        const x = ((e.clientX - rect.left) / rect.width) * 100;
        const y = ((e.clientY - rect.top) / rect.height) * 100;
        
        mainImage.style.transformOrigin = `${x}% ${y}%`;
        mainImage.style.transform = 'scale(1.5)';
    });
    
    zoomContainer.addEventListener('mouseleave', function() {
        mainImage.style.transform = 'scale(1)';
    });
}

// Premium Preloader Script
(function() {
    const loader = document.getElementById('page-loader');
    if (!loader) return;
    
    function getNavType() {
        const navEntries = performance.getEntriesByType('navigation');
        if (navEntries && navEntries[0]) return navEntries[0].type;
        if (performance.navigation) {
            return performance.navigation.type === 1 ? 'reload' : 'navigate';
        }
        return 'navigate';
    }

    function showThenHide(delay) {
        requestAnimationFrame(function () {
            loader.classList.add('is-active');
            loader.style.opacity = '1';
            loader.style.visibility = 'visible';
            loader.style.pointerEvents = 'auto';
        });
        setTimeout(function() {
            loader.classList.remove('is-active');
            loader.style.opacity = '';
            loader.style.visibility = '';
            loader.style.pointerEvents = '';
        }, delay);
    }

    function hideLoader() {
        loader.classList.remove('is-active');
        document.documentElement.classList.remove('show-preloader');
    }

    // Run immediately based on navigation type (reload only)
    var params = new URLSearchParams(window.location.search);
    var showForParam = params.get('pl') === '1';
    if (showForParam) {
        params.delete('pl');
        var newUrl = window.location.pathname + (params.toString() ? '?' + params.toString() : '') + window.location.hash;
        window.history.replaceState({}, document.title, newUrl);
    }

    if (getNavType() === 'reload' || showForParam) {
        showThenHide(1200);
        // hard stop to avoid stuck loader
        setTimeout(function () {
            hideLoader();
        }, 1500);
    } else {
        hideLoader();
    }

    // Page load event
    window.addEventListener('load', function() {
        if (getNavType() === 'reload') {
            setTimeout(function() {
                hideLoader();
            }, 1200);
            return;
        }
        setTimeout(function() {
            hideLoader();
        }, 300);
    });
    
    // Handle page show (back button)
    window.addEventListener('pageshow', function(event) {
        if (event.persisted) {
            hideLoader();
            return;
        }

        if (getNavType() === 'reload' || showForParam) {
            showThenHide(1200);
        } else {
            hideLoader();
        }
    });

})();

// Product image gallery
function initProductGallery() {
    const thumbnails = document.querySelectorAll('.thumbnail-image');
    const mainImage = document.querySelector('.main-product-image img');
    
    thumbnails.forEach(thumb => {
        thumb.addEventListener('click', function() {
            const newSrc = this.src;
            mainImage.src = newSrc;
            
            thumbnails.forEach(t => t.classList.remove('active'));
            this.classList.add('active');
        });
    });
}

// Form validation
function validateForm(formId) {
    const form = document.getElementById(formId);
    if (!form) return false;
    
    const inputs = form.querySelectorAll('input[required], textarea[required]');
    let isValid = true;
    
    inputs.forEach(input => {
        if (!input.value.trim()) {
            input.classList.add('error');
            isValid = false;
        } else {
            input.classList.remove('error');
        }
    });
    
    return isValid;
}

// Price formatting
function formatPrice(price) {
    return new Intl.NumberFormat('uz-UZ').format(price) + ' so\'m';
}

// Search functionality
function initSearch() {
    const searchInput = document.querySelector('.search-input');
    if (!searchInput) return;
    
    searchInput.addEventListener('input', function(e) {
        const searchTerm = e.target.value.toLowerCase();
        const products = document.querySelectorAll('.product-card');
        
        products.forEach(product => {
            const name = product.querySelector('.product-name').textContent.toLowerCase();
            const category = product.querySelector('.product-category').textContent.toLowerCase();
            
            if (name.includes(searchTerm) || category.includes(searchTerm)) {
                product.style.display = 'block';
            } else {
                product.style.display = 'none';
            }
        });
    });
}

// Newsletter form
const newsletterForm = document.querySelector('.newsletter-form');
if (newsletterForm) {
    newsletterForm.addEventListener('submit', function(e) {
        e.preventDefault();
        const email = this.querySelector('input[type="email"]').value;
        
        if (email) {
            showNotification('Obuna uchun rahmat!', 'success');
            this.reset();
        }
    });
}

// Initialize on page load
window.addEventListener('load', function() {
    initImageZoom();
    initProductGallery();
    initSearch();
});
