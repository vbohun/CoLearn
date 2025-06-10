document.addEventListener('DOMContentLoaded', function() {
    // Initialize Socket.IO connection
    const socket = io();
    const chatMessages = document.getElementById('chat-messages');
    const messageForm = document.getElementById('send-message-form');
    const messageInput = document.getElementById('message-input');
    
    // Join the chat room
    socket.emit('join_chat', { user_id: otherUserId });
    
    // Handle sending new messages
    messageForm.addEventListener('submit', function(e) {
        e.preventDefault();
        const message = messageInput.value.trim();
        
        if (message) {
            socket.emit('send_message', {
                receiver_id: otherUserId,
                message: message
            });
            messageInput.value = '';
            messageInput.focus();
        }
    });
    
    // Handle receiving new messages
    socket.on('receive_message', function(data) {
        appendMessage(data);
        scrollToBottom();
    });
    

    
    // Handle message editing
    document.addEventListener('click', function(e) {
        if (e.target.closest('.btn-edit')) {
            const messageId = e.target.closest('.btn-edit').dataset.messageId;
            const messageElement = document.querySelector(`.message[data-message-id="${messageId}"] .message-text`);
            const currentText = messageElement.textContent;
            
            const newText = prompt('Edit your message:', currentText);
            if (newText !== null && newText !== currentText) {
                socket.emit('edit_message', {
                    message_id: messageId,
                    message: newText
                });
            }
        }
    });
    

    
    // Handle edited messages
    socket.on('message_edited', function(data) {
        const messageElement = document.querySelector(`.message[data-message-id="${data.message_id}"] .message-text`);
        if (messageElement) {
            messageElement.textContent = data.new_text;
        }
    });
    
    // Helper function to append new messages
    function appendMessage(data) {
        const isCurrentUser = data.sender_id === currentUserId;
        const messageElement = document.createElement('div');
        messageElement.className = `message ${isCurrentUser ? 'my-message' : 'other-message'}`;
        messageElement.dataset.messageId = data.id;
        
        messageElement.innerHTML = `
            <div class="message-content">
                <div class="message-header">
                    <strong class="message-sender">${isCurrentUser ? 'You' : data.sender_name}</strong>
                    <span class="message-time">${new Date(data.sent_at).toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}</span>
                </div>
                <p class="message-text">${data.message}</p>
                ${isCurrentUser ? `
                <div class="message-actions">
                    <button class="btn-edit" data-message-id="${data.id}">
                        <i class="fas fa-edit"></i>
                    </button>
                    <button class="btn-delete" data-message-id="${data.id}">
                        <i class="fas fa-trash"></i>
                    </button>
                </div>
                ` : ''}
            </div>
        `;
        
        chatMessages.appendChild(messageElement);
    }
    
    // Helper function to scroll to bottom
    function scrollToBottom() {
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }
    
    // Initial scroll to bottom
    scrollToBottom();
});