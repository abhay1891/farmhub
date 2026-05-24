/**
 * Farm Hub Chatbot Widget
 * Premium floating chatbot for e-commerce assistance
 */

(function () {
    'use strict';

    const CHAT_API_URL = '/chatbot/api/chat/';

    // ────── State ──────
    let isOpen = false;
    let isFirstOpen = true;

    // ────── DOM Elements ──────
    const toggle = document.getElementById('chatbot-toggle');
    const badge = document.getElementById('chatbot-badge');
    const window_ = document.getElementById('chatbot-window');
    const messagesContainer = document.getElementById('chatbot-messages');
    const input = document.getElementById('chatbot-input');
    const sendBtn = document.getElementById('chatbot-send');

    // ────── Toggle Chat ──────
    function toggleChat() {
        isOpen = !isOpen;
        window_.classList.toggle('open', isOpen);
        toggle.classList.toggle('active', isOpen);

        // Update toggle icon
        if (isOpen) {
            toggle.innerHTML = `
                <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.5">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12"/>
                </svg>`;
            badge.style.display = 'none';
            input.focus();

            if (isFirstOpen) {
                isFirstOpen = false;
                showWelcomeMessage();
            }
        } else {
            toggle.innerHTML = `
                <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z"/>
                </svg>`;
        }
    }

    // ────── Welcome Message ──────
    function showWelcomeMessage() {
        const welcomeText =
            "👋 Hi there! Welcome to <strong>Farm Hub</strong>!\n\n" +
            "I can help you with:\n" +
            "• 🛒 Product info & prices\n" +
            "• 📦 Your order status\n" +
            "• 🏷️ Categories & search\n\n" +
            "How can I assist you today?";

        appendMessage('bot', welcomeText);
        showQuickChips();
    }

    // ────── Quick Action Chips ──────
    function showQuickChips() {
        const chipsData = [
            { label: '🛒 Products', msg: 'Show all products' },
            { label: '🏷️ Categories', msg: 'categories' },
            { label: '💰 Prices', msg: 'price range' },
            { label: '📦 My Orders', msg: 'my orders' },
            { label: '❓ Help', msg: 'help' },
        ];

        const chipsContainer = document.createElement('div');
        chipsContainer.className = 'chatbot-chips';

        chipsData.forEach(chip => {
            const btn = document.createElement('button');
            btn.className = 'chatbot-chip';
            btn.textContent = chip.label;
            btn.addEventListener('click', () => {
                chipsContainer.remove();
                sendMessage(chip.msg);
            });
            chipsContainer.appendChild(btn);
        });

        messagesContainer.appendChild(chipsContainer);
        scrollToBottom();
    }

    // ────── Append Message ──────
    function appendMessage(type, text) {
        const msgDiv = document.createElement('div');
        msgDiv.className = `chatbot-msg ${type}`;

        const avatar = document.createElement('div');
        avatar.className = 'chatbot-msg-avatar';
        avatar.textContent = type === 'bot' ? '🌿' : '👤';

        const bubble = document.createElement('div');
        bubble.className = 'chatbot-msg-bubble';
        bubble.innerHTML = formatMessage(text);

        msgDiv.appendChild(avatar);
        msgDiv.appendChild(bubble);
        messagesContainer.appendChild(msgDiv);
        scrollToBottom();
    }

    // ────── Format Message (Markdown-like) ──────
    function formatMessage(text) {
        if (!text) return '';
        return text
            .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')   // Bold
            .replace(/_(.+?)_/g, '<em>$1</em>')                  // Italic
            .replace(/\n/g, '<br>');                              // Line breaks
    }

    // ────── Typing Indicator ──────
    function showTyping() {
        const typingDiv = document.createElement('div');
        typingDiv.className = 'chatbot-typing';
        typingDiv.id = 'chatbot-typing-indicator';

        const avatar = document.createElement('div');
        avatar.className = 'chatbot-msg-avatar';
        avatar.style.background = 'linear-gradient(135deg, #22c55e, #16a34a)';
        avatar.style.color = 'white';
        avatar.textContent = '🌿';

        const dots = document.createElement('div');
        dots.className = 'chatbot-typing-dots';
        dots.innerHTML = '<span></span><span></span><span></span>';

        typingDiv.appendChild(avatar);
        typingDiv.appendChild(dots);
        messagesContainer.appendChild(typingDiv);
        scrollToBottom();
    }

    function hideTyping() {
        const indicator = document.getElementById('chatbot-typing-indicator');
        if (indicator) indicator.remove();
    }

    // ────── Send Message ──────
    async function sendMessage(text) {
        const message = text || input.value.trim();
        if (!message) return;

        // Show user message
        appendMessage('user', message);
        input.value = '';
        input.focus();

        // Show typing
        showTyping();

        try {
            const response = await fetch(CHAT_API_URL, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCSRFToken(),
                },
                body: JSON.stringify({ message: message }),
            });

            const data = await response.json();
            hideTyping();
            appendMessage('bot', data.response || 'Sorry, something went wrong.');
        } catch (error) {
            hideTyping();
            appendMessage('bot', '⚠️ Unable to connect. Please check your connection and try again.');
        }
    }

    // ────── CSRF Token ──────
    function getCSRFToken() {
        const cookie = document.cookie.split('; ').find(row => row.startsWith('csrftoken='));
        return cookie ? cookie.split('=')[1] : '';
    }

    // ────── Scroll to Bottom ──────
    function scrollToBottom() {
        setTimeout(() => {
            messagesContainer.scrollTop = messagesContainer.scrollHeight;
        }, 50);
    }

    // ────── Event Listeners ──────
    toggle.addEventListener('click', toggleChat);
    sendBtn.addEventListener('click', () => sendMessage());
    input.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });

    // Show badge after a delay
    setTimeout(() => {
        if (!isOpen) {
            badge.style.display = 'flex';
        }
    }, 3000);

})();
