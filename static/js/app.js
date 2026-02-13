const API_BASE = '';
let sessionId = null;
let ws = null;
let isProcessing = false;
let currentStreamEl = null;
let currentStreamText = '';

marked.setOptions({
    breaks: true,
    gfm: true,
    highlight: function(code, lang) {
        if (lang && hljs.getLanguage(lang)) {
            try { return hljs.highlight(code, { language: lang }).value; } catch (e) {}
        }
        try { return hljs.highlightAuto(code).value; } catch (e) {}
        return code;
    }
});

function init() {
    sessionId = localStorage.getItem('zenith_session_id') || generateId();
    localStorage.setItem('zenith_session_id', sessionId);

    connectWebSocket();
    checkAIStatus();
    setupEventListeners();
}

function generateId() {
    return 'z_' + Math.random().toString(36).substring(2, 12) + Date.now().toString(36);
}

function setupEventListeners() {
    const input = document.getElementById('chatInput');
    const sendBtn = document.getElementById('sendBtn');

    input.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });

    input.addEventListener('input', () => {
        input.style.height = 'auto';
        input.style.height = Math.min(input.scrollHeight, 150) + 'px';
        sendBtn.disabled = !input.value.trim();
    });

    sendBtn.addEventListener('click', sendMessage);
    document.getElementById('newChatBtn').addEventListener('click', newChat);
}

function connectWebSocket() {
    const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${location.host}/ws/${sessionId}`;

    try {
        ws = new WebSocket(wsUrl);

        ws.onopen = () => updateConnectionStatus('connected', 'Connected');

        ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            handleWSMessage(data);
        };

        ws.onclose = () => {
            updateConnectionStatus('error', 'Disconnected');
            setTimeout(connectWebSocket, 3000);
        };

        ws.onerror = () => updateConnectionStatus('error', 'Error');
    } catch (e) {
        updateConnectionStatus('error', 'Failed');
        setTimeout(connectWebSocket, 5000);
    }
}

function updateConnectionStatus(status, text) {
    const dot = document.querySelector('.status-dot');
    const statusText = document.querySelector('.status-text');
    if (dot) dot.className = 'status-dot ' + status;
    if (statusText) statusText.textContent = text;
}

function handleWSMessage(data) {
    switch (data.type) {
        case 'stream':
            if (!currentStreamEl) {
                removeTypingIndicator();
                currentStreamEl = createAIMessage();
                currentStreamText = '';
            }
            currentStreamText += data.data;
            renderStreamContent(currentStreamEl, currentStreamText);
            scrollToBottom();
            break;
        case 'status':
        case 'action':
            break;
        case 'action_result':
            break;
    }
}

function renderStreamContent(el, text) {
    const rendered = renderMarkdown(text);
    el.innerHTML = rendered;
    el.querySelectorAll('pre code').forEach((block) => {
        if (!block.classList.contains('hljs')) {
            hljs.highlightElement(block);
        }
    });
    addCopyButtons(el);
}

async function sendMessage() {
    const input = document.getElementById('chatInput');
    const message = input.value.trim();

    if (!message || isProcessing) return;

    isProcessing = true;
    input.value = '';
    input.style.height = 'auto';
    document.getElementById('sendBtn').disabled = true;

    hideWelcome();
    addUserMessage(message);
    showTypingIndicator();
    currentStreamEl = null;
    currentStreamText = '';

    try {
        const response = await fetch(`${API_BASE}/api/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message, session_id: sessionId }),
        });

        const data = await response.json();

        removeTypingIndicator();

        if (data.error) {
            addAIResponse(`Error: ${data.error}`);
        } else if (!currentStreamEl) {
            addAIResponse(data.response);
        }
    } catch (error) {
        removeTypingIndicator();
        addAIResponse(`Connection error: ${error.message}. Please try again.`);
    }

    currentStreamEl = null;
    currentStreamText = '';
    isProcessing = false;
    document.getElementById('sendBtn').disabled = !input.value.trim();
    input.focus();
}

function hideWelcome() {
    const welcome = document.getElementById('welcomeScreen');
    if (welcome) {
        welcome.style.opacity = '0';
        welcome.style.transform = 'translateY(-10px)';
        welcome.style.transition = 'all 0.3s ease';
        setTimeout(() => welcome.remove(), 300);
    }
}

function addUserMessage(text) {
    const container = document.getElementById('chatMessages');
    const msg = document.createElement('div');
    msg.className = 'message message-user';
    msg.innerHTML = `<div class="message-bubble">${escapeHtml(text)}</div>`;
    container.appendChild(msg);
    scrollToBottom();
}

function createAIMessage() {
    const container = document.getElementById('chatMessages');
    const msg = document.createElement('div');
    msg.className = 'message message-ai';
    msg.innerHTML = `
        <div class="ai-avatar">
            <svg viewBox="0 0 32 32" fill="none">
                <path d="M10 20L16 10L22 20" stroke="#3b82f6" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
                <circle cx="16" cy="20" r="1.5" fill="#3b82f6"/>
            </svg>
        </div>
        <div class="message-bubble"></div>
    `;
    container.appendChild(msg);
    return msg.querySelector('.message-bubble');
}

function addAIResponse(text) {
    const bubble = createAIMessage();
    const rendered = renderMarkdown(text);
    bubble.innerHTML = rendered;
    bubble.querySelectorAll('pre code').forEach((block) => {
        hljs.highlightElement(block);
    });
    addCopyButtons(bubble);
    scrollToBottom();
}

function renderMarkdown(text) {
    if (!text) return '';
    const raw = marked.parse(text);
    return DOMPurify.sanitize(raw, {
        ADD_TAGS: ['pre', 'code', 'span'],
        ADD_ATTR: ['class']
    });
}

function addCopyButtons(container) {
    container.querySelectorAll('pre').forEach((pre) => {
        if (pre.querySelector('.code-header')) return;

        const code = pre.querySelector('code');
        if (!code) return;

        const lang = (code.className.match(/language-(\w+)/) || ['', ''])[1];

        const header = document.createElement('div');
        header.className = 'code-header';
        header.innerHTML = `
            <span>${lang || 'code'}</span>
            <button class="copy-btn" onclick="copyCode(this)">Copy</button>
        `;
        pre.insertBefore(header, pre.firstChild);
    });
}

function copyCode(btn) {
    const pre = btn.closest('pre');
    const code = pre.querySelector('code');
    if (code) {
        navigator.clipboard.writeText(code.textContent).then(() => {
            btn.textContent = 'Copied!';
            setTimeout(() => btn.textContent = 'Copy', 2000);
        });
    }
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function showTypingIndicator() {
    const container = document.getElementById('chatMessages');
    const indicator = document.createElement('div');
    indicator.className = 'typing-indicator';
    indicator.id = 'typingIndicator';
    indicator.innerHTML = `
        <div class="ai-avatar">
            <svg viewBox="0 0 32 32" fill="none">
                <path d="M10 20L16 10L22 20" stroke="#3b82f6" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
                <circle cx="16" cy="20" r="1.5" fill="#3b82f6"/>
            </svg>
        </div>
        <div class="typing-dots">
            <span></span><span></span><span></span>
        </div>
    `;
    container.appendChild(indicator);
    scrollToBottom();
}

function removeTypingIndicator() {
    const indicator = document.getElementById('typingIndicator');
    if (indicator) indicator.remove();
}

function scrollToBottom() {
    const container = document.getElementById('chatMessages');
    requestAnimationFrame(() => {
        container.scrollTo({
            top: container.scrollHeight,
            behavior: 'smooth'
        });
    });
}

function newChat() {
    sessionId = generateId();
    localStorage.setItem('zenith_session_id', sessionId);

    const container = document.getElementById('chatMessages');
    container.innerHTML = `
        <div class="welcome-screen" id="welcomeScreen">
            <div class="welcome-logo">
                <svg width="56" height="56" viewBox="0 0 32 32" fill="none">
                    <defs>
                        <linearGradient id="welcomeGrad2" x1="0%" y1="0%" x2="100%" y2="100%">
                            <stop offset="0%" style="stop-color:#3b82f6"/>
                            <stop offset="100%" style="stop-color:#8b5cf6"/>
                        </linearGradient>
                    </defs>
                    <circle cx="16" cy="16" r="14" stroke="url(#welcomeGrad2)" stroke-width="2" fill="none"/>
                    <path d="M10 20L16 10L22 20" stroke="url(#welcomeGrad2)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
                    <circle cx="16" cy="20" r="2" fill="url(#welcomeGrad2)"/>
                </svg>
            </div>
            <h1 class="welcome-title">Apa yang bisa saya bantu?</h1>
            <p class="welcome-subtitle">Zenith AI siap membantu Anda membangun proyek software.</p>
            <div class="suggestion-grid">
                <button class="suggestion-card" onclick="useSuggestion('Buatkan aplikasi web Python Flask sederhana')">
                    <div class="suggestion-icon">
                        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>
                    </div>
                    <span>Buatkan aplikasi web Flask</span>
                </button>
                <button class="suggestion-card" onclick="useSuggestion('Buatkan halaman HTML dengan CSS modern')">
                    <div class="suggestion-icon">
                        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2" ry="2"/><line x1="3" y1="9" x2="21" y2="9"/><line x1="9" y1="21" x2="9" y2="9"/></svg>
                    </div>
                    <span>Buat halaman HTML modern</span>
                </button>
                <button class="suggestion-card" onclick="useSuggestion('Jelaskan cara kerja REST API')">
                    <div class="suggestion-icon">
                        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>
                    </div>
                    <span>Jelaskan REST API</span>
                </button>
                <button class="suggestion-card" onclick="useSuggestion('Bantu saya debug kode Python')">
                    <div class="suggestion-icon">
                        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/></svg>
                    </div>
                    <span>Debug kode Python</span>
                </button>
            </div>
        </div>
    `;

    currentStreamEl = null;
    currentStreamText = '';
    isProcessing = false;

    if (ws) ws.close();
    connectWebSocket();
}

async function checkAIStatus() {
    try {
        const response = await fetch(`${API_BASE}/api/status`);
        const data = await response.json();
        if (data.llm_configured) {
            updateConnectionStatus('connected', 'Online');
        }
    } catch (e) {}
}

function useSuggestion(text) {
    document.getElementById('chatInput').value = text;
    document.getElementById('sendBtn').disabled = false;
    sendMessage();
}

document.addEventListener('DOMContentLoaded', init);
