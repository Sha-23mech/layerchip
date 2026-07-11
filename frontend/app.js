// ============================================
// LYERCiP - Frontend Logic
// Chat interface + Live layer panel
// ============================================

const chatForm = document.getElementById('chat-form');
const userInput = document.getElementById('user-input');
const chatWindow = document.getElementById('chat-window');
const layerList = document.getElementById('layer-list');
const layerStats = document.getElementById('layer-stats');
const refreshBtn = document.getElementById('refresh-layers');
const layerSearch = document.getElementById('layer-search');
const statusDot = document.getElementById('status-dot');
const statusText = document.getElementById('status-text');

const API = 'http://localhost:8002';
let allLayers = [];

// ===== HELPERS =====

function appendMessage(role, html) {
    const msgDiv = document.createElement('div');
    msgDiv.className = `chat-message ${role}`;
    
    if (role === 'bot') {
        const avatar = document.createElement('div');
        avatar.className = 'avatar bot-avatar';
        avatar.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
            <rect x="3" y="3" width="7" height="7" rx="1"/>
            <rect x="14" y="3" width="7" height="7" rx="1"/>
            <rect x="3" y="14" width="7" height="7" rx="1"/>
            <rect x="14" y="14" width="7" height="7" rx="1"/>
        </svg>`;
        msgDiv.appendChild(avatar);
    }
    
    const bubble = document.createElement('div');
    bubble.className = 'message-bubble';
    bubble.innerHTML = html;
    msgDiv.appendChild(bubble);
    chatWindow.appendChild(msgDiv);
    chatWindow.scrollTop = chatWindow.scrollHeight;
}

function showTyping() {
    const msgDiv = document.createElement('div');
    msgDiv.className = 'chat-message bot';
    msgDiv.id = 'typing-msg';
    
    const avatar = document.createElement('div');
    avatar.className = 'avatar bot-avatar';
    avatar.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
        <rect x="3" y="3" width="7" height="7" rx="1"/>
        <rect x="14" y="3" width="7" height="7" rx="1"/>
        <rect x="3" y="14" width="7" height="7" rx="1"/>
        <rect x="14" y="14" width="7" height="7" rx="1"/>
    </svg>`;
    msgDiv.appendChild(avatar);
    
    const bubble = document.createElement('div');
    bubble.className = 'message-bubble';
    bubble.innerHTML = `<div class="typing-indicator"><span></span><span></span><span></span></div>`;
    msgDiv.appendChild(bubble);
    
    chatWindow.appendChild(msgDiv);
    chatWindow.scrollTop = chatWindow.scrollHeight;
}

function removeTyping() {
    const el = document.getElementById('typing-msg');
    if (el) el.remove();
}

// AutoCAD color index → CSS hex (common colors)
const ACI_COLORS = {
    0: '#000000', 1: '#FF0000', 2: '#FFFF00', 3: '#00FF00', 4: '#00FFFF',
    5: '#0000FF', 6: '#FF00FF', 7: '#FFFFFF', 8: '#808080', 9: '#C0C0C0',
    10: '#FF0000', 11: '#FF7F7F', 12: '#CC0000', 30: '#FF7F00', 40: '#FF9F00',
    41: '#FFBF00', 50: '#FFFF00', 62: '#BFFF00', 70: '#00FF00', 80: '#00FF7F',
    90: '#00FFFF', 100: '#007FFF', 110: '#0000FF', 130: '#7F00FF', 140: '#FF00FF',
    150: '#FF007F', 200: '#4A4A4A', 250: '#333333', 251: '#3D3D3D', 252: '#4D4D4D',
    253: '#666666', 254: '#808080', 255: '#CCCCCC', 256: '#AAAAAA'
};

function aciToHex(colorIndex) {
    if (ACI_COLORS[colorIndex]) return ACI_COLORS[colorIndex];
    // Generate a color from index for unmapped values
    const hue = (colorIndex * 137) % 360;
    return `hsl(${hue}, 70%, 50%)`;
}

// ===== CONNECTION CHECK =====

async function checkConnection() {
    try {
        const res = await fetch(`${API}/status`);
        const data = await res.json();
        if (data.connected) {
            statusDot.className = 'dot online';
            statusText.textContent = data.drawing || 'Connected';
        } else {
            statusDot.className = 'dot offline';
            statusText.textContent = 'No AutoCAD';
        }
    } catch {
        statusDot.className = 'dot offline';
        statusText.textContent = 'Server offline';
    }
}

// ===== LAYER LIST =====

async function loadLayers() {
    refreshBtn.classList.add('spinning');
    try {
        const res = await fetch(`${API}/layers`);
        const data = await res.json();
        allLayers = data.layers || [];
        renderLayers(allLayers);
        layerStats.textContent = `${allLayers.length} layers loaded`;
    } catch {
        layerList.innerHTML = '<div class="layer-placeholder">Cannot connect to server</div>';
        layerStats.textContent = '';
    }
    setTimeout(() => refreshBtn.classList.remove('spinning'), 400);
}

function renderLayers(layers) {
    if (!layers.length) {
        layerList.innerHTML = '<div class="layer-placeholder">No layers found</div>';
        return;
    }
    layerList.innerHTML = layers.map(l => {
        const isOn = l.on;
        const isFrozen = l.frozen;
        const isLocked = l.locked;

        return `
        <div class="layer-item ${!isOn ? 'off' : ''} ${isFrozen ? 'frozen' : ''}">
            <div class="layer-swatch" style="background:${aciToHex(l.color)}"></div>
            <div class="layer-name" title="${l.name}">${l.name}</div>
            <div class="layer-actions">
                <div class="action-icon ${isOn ? 'active' : ''}" title="Turn ${isOn ? 'Off' : 'On'}" onclick="toggleLayer('${l.name}', 'on', ${!isOn})">
                    ${isOn ? 
                        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>' : 
                        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"/><line x1="1" y1="1" x2="23" y2="23"/></svg>'
                    }
                </div>
                <div class="action-icon ${isFrozen ? 'active' : ''}" title="${isFrozen ? 'Thaw' : 'Freeze'}" onclick="toggleLayer('${l.name}', 'freeze', ${!isFrozen})">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <line x1="12" y1="2" x2="12" y2="22"></line><line x1="2" y1="12" x2="22" y2="12"></line>
                        <line x1="4.93" y1="4.93" x2="19.07" y2="19.07"></line><line x1="19.07" y1="4.93" x2="4.93" y2="19.07"></line>
                    </svg>
                </div>
                <div class="action-icon ${isLocked ? 'active' : ''}" title="${isLocked ? 'Unlock' : 'Lock'}" onclick="toggleLayer('${l.name}', 'lock', ${!isLocked})">
                    ${isLocked ? 
                        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>' : 
                        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 9.9-1"/></svg>'
                    }
                </div>
            </div>
            <div class="layer-color-id">${l.color}</div>
        </div>
    `;}).join('');
}

async function toggleLayer(name, prop, value) {
    const action = value ? (prop === 'on' ? 'turn on' : prop) : (prop === 'on' ? 'turn off' : `un${prop}`);
    const message = `${action} layer ${name}`;
    await sendCommand(message);
}

async function sendCommand(message) {
    if (!message) return;
    
    // If it's a quick action, we don't necessarily want to show the user's message in chat
    // but for "Agent" feel, we append it.
    appendMessage('user', message);
    showTyping();

    try {
        const res = await fetch(`${API}/command`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message })
        });
        const data = await res.json();
        removeTyping();

        if (data.status === 'success') {
            let html = data.message;
            if (data.results) {
                html += `<div class="result-card success">${data.results}</div>`;
            }
            appendMessage('bot', html);
            loadLayers();
        } else {
            appendMessage('bot', `${data.message}`);
        }
    } catch (err) {
        removeTyping();
        appendMessage('bot', 'Error communicating with server.');
    }
}

layerSearch.addEventListener('input', (e) => {
    const q = e.target.value.toLowerCase();
    const filtered = allLayers.filter(l => l.name.toLowerCase().includes(q));
    renderLayers(filtered);
});

refreshBtn.addEventListener('click', loadLayers);

// ===== CHAT FORM =====

chatForm.addEventListener('submit', (e) => {
    e.preventDefault();
    const message = userInput.value.trim();
    if (!message) return;
    userInput.value = '';
    sendCommand(message);
});

// ===== INIT =====
checkConnection();
loadLayers();
setInterval(checkConnection, 5000);
