// Shared utility functions for the application

// Show notification messages
function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.textContent = message;
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        padding: 15px 25px;
        background: ${type === 'success' ? '#28a745' : type === 'error' ? '#dc3545' : '#667eea'};
        color: white;
        border-radius: 5px;
        box-shadow: 0 5px 15px rgba(0,0,0,0.2);
        z-index: 1000;
        animation: slideIn 0.3s ease;
    `;
    
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease';
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

// Add CSS animations
const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn {
        from {
            transform: translateX(400px);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }
    
    @keyframes slideOut {
        from {
            transform: translateX(0);
            opacity: 1;
        }
        to {
            transform: translateX(400px);
            opacity: 0;
        }
    }
`;
document.head.appendChild(style);
+
// Validate file size
function validateFileSize(file, maxSizeMB = 16) {
    const maxSize = maxSizeMB * 1024 * 1024;
    if (file.size > maxSize) {
        showNotification(`File size must be less than ${maxSizeMB}MB`, 'error');
        return false;
    }
    return true;
}

// Validate image file type
function validateImageType(file) {
    const validTypes = ['image/jpeg', 'image/jpg', 'image/png'];
    if (!validTypes.includes(file.type)) {
        showNotification('Please upload a valid image file (JPEG or PNG)', 'error');
        return false;
    }
    return true;
}

// Format confidence percentage with color
function formatConfidence(confidence) {
    let color;
    if (confidence >= 90) color = '#28a745';
    else if (confidence >= 70) color = '#ffc107';
    else color = '#dc3545';
    
    return `<span style="color: ${color}; font-weight: bold;">${confidence.toFixed(2)}%</span>`;
}

// Export functions for use in other scripts
window.appUtils = {
    showNotification,
    validateFileSize,
    validateImageType,
    formatConfidence
};