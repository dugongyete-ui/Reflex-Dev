const API_BASE = '';
let sessionId = null;
let ws = null;
let isProcessing = false;

function init() {
    sessionId = localStorage.getItem('session_id') || generateId();
    localStorage.setItem('session_id', sessionId);
    document.getElementById('sessionIdInput').value = sessionId;
    
    connectWebSocket();
    loadWorkspaceFiles();
    checkAIStatus();
    setupEventListeners();
}

function generateId() {
    return Math.random().toString(36).substring(2, 10);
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
        input.style.height = Math.min(input.scrollHeight, 120) + 'px';
    });
    
    sendBtn.addEventListener('click', sendMessage);
    document.getElementById('newChatBtn').addEventListener('click', newChat);
    document.getElementById('settingsBtn').addEventListener('click', toggleSettings);
}

function connectWebSocket() {
    const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${location.host}/ws/${sessionId}`;
    
    try {
        ws = new WebSocket(wsUrl);
        
        ws.onopen = () => {
            updateConnectionStatus('connected', 'Connected');
        };
        
        ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            handleWSMessage(data);
        };
        
        ws.onclose = () => {
            updateConnectionStatus('error', 'Disconnected');
            setTimeout(connectWebSocket, 3000);
        };
        
        ws.onerror = () => {
            updateConnectionStatus('error', 'Error');
        };
    } catch (e) {
        updateConnectionStatus('error', 'Failed');
        setTimeout(connectWebSocket, 5000);
    }
}

function updateConnectionStatus(status, text) {
    const dot = document.querySelector('.status-dot');
    const statusText = document.querySelector('.status-text');
    dot.className = 'status-dot ' + status;
    statusText.textContent = text;
}

function handleWSMessage(data) {
    switch (data.type) {
        case 'status':
            addTerminalLine(data.data, 'info');
            break;
        case 'action':
            addTerminalLine(`> ${data.data}`, 'info');
            break;
        case 'action_result':
            const resultClass = data.data.success ? 'success' : 'error';
            addTerminalLine(`  ${data.data.action}: ${data.data.success ? 'OK' : 'FAILED'}`, resultClass);
            loadWorkspaceFiles();
            break;
        case 'stream':
            appendToLastAssistantMessage(data.data);
            break;
        case 'workspace_update':
            renderFiles(data.data.files || []);
            break;
    }
}

async function sendMessage() {
    const input = document.getElementById('chatInput');
    const message = input.value.trim();
    
    if (!message || isProcessing) return;
    
    isProcessing = true;
    input.value = '';
    input.style.height = 'auto';
    document.getElementById('sendBtn').disabled = true;
    
    clearWelcome();
    addMessage('user', message);
    showTypingIndicator();
    
    try {
        const response = await fetch(`${API_BASE}/api/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message, session_id: sessionId }),
        });
        
        const data = await response.json();
        
        if (data.error) {
            removeTypingIndicator();
            addMessage('assistant', `Error: ${data.error}`);
        } else {
            removeTypingIndicator();
            addMessage('assistant', data.response);
            
            if (data.actions && data.actions.length > 0) {
                loadWorkspaceFiles();
            }
        }
    } catch (error) {
        removeTypingIndicator();
        addMessage('assistant', `Connection error: ${error.message}. Please try again.`);
    }
    
    isProcessing = false;
    document.getElementById('sendBtn').disabled = false;
    input.focus();
}

function clearWelcome() {
    const welcome = document.querySelector('.welcome-message');
    if (welcome) welcome.remove();
}

function addMessage(role, content) {
    const container = document.getElementById('chatMessages');
    const msgDiv = document.createElement('div');
    msgDiv.className = `message ${role}`;
    
    const avatarText = role === 'user' ? 'U' : 'AI';
    const roleName = role === 'user' ? 'You' : 'AI Assistant';
    
    const formattedContent = formatMessage(content);
    
    msgDiv.innerHTML = `
        <div class="message-avatar">${avatarText}</div>
        <div class="message-content">
            <div class="message-role">${roleName}</div>
            <div class="message-text">${formattedContent}</div>
        </div>
    `;
    
    container.appendChild(msgDiv);
    container.scrollTop = container.scrollHeight;
}

function formatMessage(text) {
    if (!text) return '';
    
    text = text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    
    text = text.replace(/```(\w*)\n?([\s\S]*?)```/g, (match, lang, code) => {
        return `<pre><code>${code.trim()}</code></pre>`;
    });
    
    text = text.replace(/`([^`]+)`/g, '<code>$1</code>');
    text = text.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
    text = text.replace(/\*([^*]+)\*/g, '<em>$1</em>');
    
    return text;
}

function appendToLastAssistantMessage(text) {
    const messages = document.querySelectorAll('.message.assistant .message-text');
    if (messages.length > 0) {
        const last = messages[messages.length - 1];
        last.textContent += text;
    }
}

function showTypingIndicator() {
    const container = document.getElementById('chatMessages');
    const indicator = document.createElement('div');
    indicator.className = 'message assistant';
    indicator.id = 'typingIndicator';
    indicator.innerHTML = `
        <div class="message-avatar">AI</div>
        <div class="message-content">
            <div class="typing-indicator">
                <span></span><span></span><span></span>
            </div>
        </div>
    `;
    container.appendChild(indicator);
    container.scrollTop = container.scrollHeight;
}

function removeTypingIndicator() {
    const indicator = document.getElementById('typingIndicator');
    if (indicator) indicator.remove();
}

async function loadWorkspaceFiles() {
    try {
        const response = await fetch(`${API_BASE}/api/workspace/files?session_id=${sessionId}`);
        const data = await response.json();
        renderFiles(data.files || []);
    } catch (e) {
        console.log('Could not load workspace files');
    }
}

function renderFiles(files) {
    const tree = document.getElementById('fileTree');
    
    if (!files || files.length === 0) {
        tree.innerHTML = `
            <div class="empty-state">
                <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
                    <path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/>
                </svg>
                <p>Workspace is empty</p>
                <small>Ask the AI to create files</small>
            </div>
        `;
        return;
    }
    
    const dirs = files.filter(f => f.is_dir).sort((a, b) => a.name.localeCompare(b.name));
    const regularFiles = files.filter(f => !f.is_dir).sort((a, b) => a.name.localeCompare(b.name));
    const sorted = [...dirs, ...regularFiles];
    
    tree.innerHTML = sorted.map(f => `
        <div class="file-item ${f.is_dir ? 'directory' : ''}" onclick="viewFile('${f.path}', ${f.is_dir})" title="${f.path}">
            <span class="file-icon">${f.is_dir ? '&#128193;' : '&#128196;'}</span>
            <span>${f.name}</span>
            ${f.size !== null && f.size !== undefined ? `<span class="file-size">${formatSize(f.size)}</span>` : ''}
        </div>
    `).join('');
}

function formatSize(bytes) {
    if (bytes < 1024) return bytes + 'B';
    if (bytes < 1048576) return (bytes / 1024).toFixed(1) + 'KB';
    return (bytes / 1048576).toFixed(1) + 'MB';
}

async function viewFile(path, isDir) {
    if (isDir) return;
    try {
        const response = await fetch(`${API_BASE}/api/workspace/file?path=${encodeURIComponent(path)}&session_id=${sessionId}`);
        const data = await response.json();
        if (data.content) {
            switchTab('terminal');
            addTerminalLine(`--- ${path} ---`, 'info');
            data.content.split('\n').forEach(line => addTerminalLine(line, ''));
            addTerminalLine('---', 'info');
        }
    } catch (e) {
        addTerminalLine(`Error reading file: ${e.message}`, 'error');
    }
}

function addTerminalLine(text, className) {
    const terminal = document.getElementById('terminalOutput');
    const line = document.createElement('div');
    line.className = `terminal-line ${className || ''}`;
    line.textContent = text;
    terminal.appendChild(line);
    terminal.scrollTop = terminal.scrollHeight;
}

function switchTab(tabName) {
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.tab === tabName);
    });
    document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.remove('active');
    });
    document.getElementById(tabName + 'Tab').classList.add('active');
}

function newChat() {
    sessionId = generateId();
    localStorage.setItem('session_id', sessionId);
    document.getElementById('sessionIdInput').value = sessionId;
    document.getElementById('chatMessages').innerHTML = `
        <div class="welcome-message">
            <div class="welcome-icon">
                <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
                    <path d="M12 2a10 10 0 1 0 10 10A10 10 0 0 0 12 2z"/>
                    <path d="M12 16v-4M12 8h.01"/>
                </svg>
            </div>
            <h3>Welcome to AI Dev Platform</h3>
            <p>I can help you build software projects. Try asking me to:</p>
            <div class="suggestions">
                <button class="suggestion-btn" onclick="useSuggestion('Create a simple Python Flask web app')">Create a Python Flask app</button>
                <button class="suggestion-btn" onclick="useSuggestion('Show me the workspace files')">Show workspace files</button>
                <button class="suggestion-btn" onclick="useSuggestion('Create an HTML page with CSS styling')">Create an HTML page</button>
            </div>
        </div>
    `;
    document.getElementById('terminalOutput').innerHTML = '<div class="terminal-line system">New session started.</div>';
    
    if (ws) ws.close();
    connectWebSocket();
    loadWorkspaceFiles();
}

function toggleSettings() {
    const modal = document.getElementById('settingsModal');
    modal.style.display = modal.style.display === 'none' ? 'flex' : 'none';
}

async function checkAIStatus() {
    try {
        const response = await fetch(`${API_BASE}/api/status`);
        const data = await response.json();
        const badge = document.getElementById('aiStatus');
        if (data.llm_configured) {
            badge.textContent = 'OpenAI Connected';
            badge.className = 'badge configured';
        } else {
            badge.textContent = 'Demo Mode (No API Key)';
            badge.className = 'badge not-configured';
        }
    } catch (e) {
        const badge = document.getElementById('aiStatus');
        badge.textContent = 'Server Offline';
        badge.className = 'badge not-configured';
    }
}

function useSuggestion(text) {
    document.getElementById('chatInput').value = text;
    sendMessage();
}

document.addEventListener('DOMContentLoaded', init);
