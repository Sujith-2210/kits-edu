document.addEventListener('DOMContentLoaded', function() {
    // Page loader
    const loader = document.querySelector('.page-loader');
    if (loader) {
        setTimeout(() => {
            loader.classList.add('hide-loader');
        }, 500);
    }

    // Sidebar toggle
    const sidebarToggle = document.getElementById('sidebar-toggle');
    const sidebar = document.querySelector('.sidebar');
    
    if (sidebarToggle && sidebar) {
        sidebarToggle.addEventListener('click', function() {
            sidebar.classList.toggle('active');
        });
    }

    // Theme toggle
    const themeToggle = document.getElementById('theme-toggle-btn');
    const body = document.body;
    const moonIcon = themeToggle?.querySelector('.fa-moon');
    const sunIcon = themeToggle?.querySelector('.fa-sun');
    
    function setTheme(isDark) {
        if (isDark) {
            body.classList.add('dark-mode');
            if (moonIcon && sunIcon) {
                moonIcon.style.display = 'none';
                sunIcon.style.display = 'block';
            }
            localStorage.setItem('theme', 'dark');
        } else {
            body.classList.remove('dark-mode');
            if (moonIcon && sunIcon) {
                moonIcon.style.display = 'block';
                sunIcon.style.display = 'none';
            }
            localStorage.setItem('theme', 'light');
        }
    }
    
    // Check saved theme
    const savedTheme = localStorage.getItem('theme');
    if (savedTheme === 'dark') {
        setTheme(true);
    } else {
        setTheme(false);
    }
    
    if (themeToggle) {
        themeToggle.addEventListener('click', function() {
            const isDarkMode = body.classList.contains('dark-mode');
            setTheme(!isDarkMode);
        });
    }

    // Tabs functionality
    const tabs = document.querySelectorAll('.tab-button');
    if (tabs.length > 0) {
        tabs.forEach(tab => {
            tab.addEventListener('click', () => {
                const tabId = tab.getAttribute('data-tab');
                const tabContent = document.querySelector(`.tab-panel[data-tab="${tabId}"]`);
                
                // Remove active class from all tabs and panels
                document.querySelectorAll('.tab-button').forEach(t => t.classList.remove('active'));
                document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
                
                // Add active class to clicked tab and its panel
                tab.classList.add('active');
                tabContent.classList.add('active');
            });
        });
        
        // Activate first tab by default
        tabs[0].click();
    }

    // Auto-hide alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert');
    if (alerts.length > 0) {
        alerts.forEach(alert => {
            setTimeout(() => {
                alert.style.opacity = '0';
                alert.style.height = '0';
                alert.style.margin = '0';
                alert.style.padding = '0';
                alert.style.overflow = 'hidden';
                
                setTimeout(() => {
                    alert.remove();
                }, 300);
            }, 5000);
        });
    }

    // Initialize any charts
    initializeCharts();

    // Add glow effect to specified elements
    const glowElements = document.querySelectorAll('.apply-glow');
    if (glowElements.length > 0) {
        glowElements.forEach(element => {
            element.classList.add('glow-effect');
        });
    }

    // Tooltips
    const tooltips = document.querySelectorAll('[data-tooltip]');
    if (tooltips.length > 0) {
        tooltips.forEach(tooltip => {
            tooltip.addEventListener('mouseenter', function() {
                const text = this.getAttribute('data-tooltip');
                const tooltipEl = document.createElement('div');
                tooltipEl.classList.add('tooltip');
                tooltipEl.textContent = text;
                document.body.appendChild(tooltipEl);
                
                const rect = this.getBoundingClientRect();
                const tooltipRect = tooltipEl.getBoundingClientRect();
                
                tooltipEl.style.top = `${rect.top - tooltipRect.height - 10}px`;
                tooltipEl.style.left = `${rect.left + (rect.width / 2) - (tooltipRect.width / 2)}px`;
                tooltipEl.style.opacity = '1';
            });
            
            tooltip.addEventListener('mouseleave', function() {
                const tooltipEl = document.querySelector('.tooltip');
                if (tooltipEl) {
                    tooltipEl.remove();
                }
            });
        });
    }

    // Add fade-in animation to cards
    const cards = document.querySelectorAll('.card');
    cards.forEach((card, index) => {
        card.style.animationDelay = `${index * 0.1}s`;
        card.classList.add('fade-in');
    });

    // Add slide-in animation to feature cards
    const featureCards = document.querySelectorAll('.feature-card');
    featureCards.forEach((card, index) => {
        card.style.animationDelay = `${index * 0.1}s`;
        if (index % 2 === 0) {
            card.classList.add('slide-in-left');
        } else {
            card.classList.add('slide-in-right');
        }
    });

    // Close alert messages after 5 seconds
    const alerts2 = document.querySelectorAll('.alert');
    alerts2.forEach(alert => {
        setTimeout(() => {
            alert.style.opacity = '0';
            alert.style.transform = 'translateY(-10px)';
            setTimeout(() => {
                alert.remove();
            }, 300);
        }, 5000);
    });

    // Add ripple effect to buttons
    const buttons = document.querySelectorAll('.btn');
    buttons.forEach(button => {
        button.addEventListener('click', function(e) {
            const x = e.clientX - e.target.getBoundingClientRect().left;
            const y = e.clientY - e.target.getBoundingClientRect().top;
            
            const ripple = document.createElement('span');
            ripple.classList.add('ripple');
            ripple.style.left = `${x}px`;
            ripple.style.top = `${y}px`;
            
            this.appendChild(ripple);
            
            setTimeout(() => {
                ripple.remove();
            }, 600);
        });
    });

    // Smooth scrolling for anchor links
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function(e) {
            e.preventDefault();
            
            const targetId = this.getAttribute('href');
            if (targetId === '#') return;
            
            const targetElement = document.querySelector(targetId);
            if (targetElement) {
                targetElement.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });

    // Toggle mobile menu
    const menuToggle = document.querySelector('.menu-toggle');
    const mainNav = document.querySelector('.main-nav');
    
    if (menuToggle && mainNav) {
        menuToggle.addEventListener('click', function() {
            mainNav.classList.toggle('active');
            this.classList.toggle('active');
        });
    }

    // Add active class to current page in navigation
    const currentLocation = window.location.pathname;
    const navLinks = document.querySelectorAll('.main-nav a');
    
    navLinks.forEach(link => {
        if (link.getAttribute('href') === currentLocation) {
            link.classList.add('active');
        }
    });
});

// Function to initialize charts
function initializeCharts() {
    // Check if there are any charts to initialize
    const attendanceChartEl = document.getElementById('attendanceChart');
    const performanceChartEl = document.getElementById('performanceChart');
    
    if (attendanceChartEl) {
        const ctx = attendanceChartEl.getContext('2d');
        new Chart(ctx, {
            type: 'bar',
            data: {
                labels: attendanceChartEl.dataset.labels ? JSON.parse(attendanceChartEl.dataset.labels) : [],
                datasets: [{
                    label: 'Attendance Rate (%)',
                    data: attendanceChartEl.dataset.values ? JSON.parse(attendanceChartEl.dataset.values) : [],
                    backgroundColor: 'rgba(98, 0, 234, 0.6)',
                    borderColor: 'rgba(98, 0, 234, 1)',
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                scales: {
                    y: {
                        beginAtZero: true,
                        max: 100
                    }
                },
                animation: {
                    duration: 1500,
                    easing: 'easeInOutQuart'
                }
            }
        });
    }
    
    if (performanceChartEl) {
        const ctx = performanceChartEl.getContext('2d');
        new Chart(ctx, {
            type: 'line',
            data: {
                labels: performanceChartEl.dataset.labels ? JSON.parse(performanceChartEl.dataset.labels) : [],
                datasets: [{
                    label: 'Test Scores',
                    data: performanceChartEl.dataset.values ? JSON.parse(performanceChartEl.dataset.values) : [],
                    backgroundColor: 'rgba(3, 218, 198, 0.2)',
                    borderColor: 'rgba(3, 218, 198, 1)',
                    tension: 0.4,
                    fill: true
                }]
            },
            options: {
                responsive: true,
                scales: {
                    y: {
                        beginAtZero: true
                    }
                },
                animation: {
                    duration: 1500,
                    easing: 'easeInOutQuart'
                }
            }
        });
    }
}

// Function to handle test form submission
function submitTestAnswer(questionId, formId) {
    const form = document.getElementById(formId);
    if (!form) return;
    
    const formData = new FormData(form);
    const selectedOption = formData.get('answer');
    
    if (!selectedOption) {
        showNotification('Please select an answer', 'warning');
        return;
    }
    
    fetch('/submit-test-answer', {
        method: 'POST',
        body: formData
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotification('Answer submitted successfully', 'success');
            if (data.nextQuestion) {
                // Go to next question
                window.location.href = `/test?question=${data.nextQuestion}`;
            } else {
                // Test complete
                window.location.href = '/test-complete';
            }
        } else {
            showNotification(data.message || 'Error submitting answer', 'danger');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotification('An error occurred', 'danger');
    });
}

// Function to show notifications
function showNotification(message, type = 'info') {
    const notificationContainer = document.getElementById('notification-container');
    if (!notificationContainer) {
        const container = document.createElement('div');
        container.id = 'notification-container';
        container.style.position = 'fixed';
        container.style.top = '20px';
        container.style.right = '20px';
        container.style.zIndex = '1000';
        document.body.appendChild(container);
    }
    
    const notification = document.createElement('div');
    notification.classList.add('notification', `notification-${type}`);
    notification.innerHTML = `
        <div class="notification-content">
            <i class="fas ${getIconForType(type)}"></i>
            <span>${message}</span>
        </div>
        <button class="notification-close">
            <i class="fas fa-times"></i>
        </button>
    `;
    
    document.getElementById('notification-container').appendChild(notification);
    
    // Apply entrance animation
    setTimeout(() => {
        notification.style.transform = 'translateX(0)';
        notification.style.opacity = '1';
    }, 10);
    
    // Self-remove after 5 seconds
    setTimeout(() => {
        notification.style.transform = 'translateX(100%)';
        notification.style.opacity = '0';
        
        setTimeout(() => {
            notification.remove();
        }, 300);
    }, 5000);
    
    // Close button functionality
    notification.querySelector('.notification-close').addEventListener('click', () => {
        notification.style.transform = 'translateX(100%)';
        notification.style.opacity = '0';
        
        setTimeout(() => {
            notification.remove();
        }, 300);
    });
}

function getIconForType(type) {
    switch (type) {
        case 'success': return 'fa-check-circle';
        case 'warning': return 'fa-exclamation-triangle';
        case 'danger': return 'fa-times-circle';
        case 'info':
        default: return 'fa-info-circle';
    }
}

// Initialize AI Chat
const chatForm = document.getElementById('chat-form');
if (chatForm) {
    chatForm.addEventListener('submit', function(e) {
        e.preventDefault();
        
        const input = document.getElementById('chat-input');
        const message = input.value.trim();
        
        if (!message) return;
        
        // Add user message to chat
        addChatMessage(message, 'user');
        
        // Clear input
        input.value = '';
        
        // Show typing indicator
        showTypingIndicator();
        
        // Send message to backend
        fetch('/ai-chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ message })
        })
        .then(response => response.json())
        .then(data => {
            // Hide typing indicator
            hideTypingIndicator();
            
            // Add AI response to chat
            addChatMessage(data.message, 'ai');
            
            // Scroll to bottom
            scrollChatToBottom();
        })
        .catch(error => {
            console.error('Error:', error);
            hideTypingIndicator();
            addChatMessage('Sorry, there was an error processing your request.', 'ai');
            scrollChatToBottom();
        });
    });
}

function addChatMessage(message, sender) {
    const chatMessages = document.querySelector('.chat-messages');
    if (!chatMessages) return;
    
    const messageElement = document.createElement('div');
    messageElement.classList.add('chat-message', `chat-message-${sender}`);
    messageElement.textContent = message;
    
    chatMessages.appendChild(messageElement);
    scrollChatToBottom();
}

function showTypingIndicator() {
    const chatMessages = document.querySelector('.chat-messages');
    if (!chatMessages) return;
    
    const indicator = document.createElement('div');
    indicator.classList.add('chat-message', 'chat-message-ai', 'typing-indicator');
    indicator.innerHTML = '<span></span><span></span><span></span>';
    
    chatMessages.appendChild(indicator);
    scrollChatToBottom();
}

function hideTypingIndicator() {
    const indicator = document.querySelector('.typing-indicator');
    if (indicator) {
        indicator.remove();
    }
}

function scrollChatToBottom() {
    const chatMessages = document.querySelector('.chat-messages');
    if (chatMessages) {
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }
}
