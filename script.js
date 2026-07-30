// === CONFIGURATION ===
const API_URL = 'http://localhost:11434/api/chat';
const MODEL = 'codegemma:7b';
const SYSTEM_PROMPT = 'You are a helpful assistant.';

// === DOM REFERENCES ===
const outputEl = document.getElementById('output');
const inputEl = document.getElementById('user-input');
const statusIndicator = document.getElementById('status-indicator');
const statusText = document.getElementById('status-text');

// === STATE ===
let messages = [{ role: 'system', content: SYSTEM_PROMPT }];
let isProcessing = false;

// === HELPERS ===

// Scroll output to bottom
function scrollToBottom() {
    outputEl.scrollTop = outputEl.scrollHeight;
}

// Add a line to the output
function addLine(className, promptLabel, content) {
    const div = document.createElement('div');
    div.className = `line ${className}`;
    if (promptLabel) {
        const span = document.createElement('span');
        span.className = 'prompt';
        span.textContent = `[${promptLabel}]`;
        div.appendChild(span);
    }
    const text = document.createTextNode(content || '');
    div.appendChild(text);
    outputEl.appendChild(div);
    scrollToBottom();
    return div;
}

// Add thinking indicator
let thinkingEl = null;
function showThinking() {
    hideThinking();
    const div = document.createElement('div');
    div.className = 'line thinking-line';
    div.id = 'thinking';
    div.textContent = '⏳ Thinking...';
    outputEl.appendChild(div);
    scrollToBottom();
    thinkingEl = div;
}

function hideThinking() {
    if (thinkingEl) {
        thinkingEl.remove();
        thinkingEl = null;
    }
}

// Set status
function setStatus(text, isError) {
    statusText.textContent = text;
    statusIndicator.style.color = isError ? '#ff4444' : '#00ff41';
}

// === OLLAMA API CALL (streaming) ===
async function sendMessage(content) {
    const userMessage = { role: 'user', content };
    messages.push(userMessage);

    addLine('user', 'You', content);
    showThinking();
    setStatus('AI is responding...');

    isProcessing = true;

    try {
        const response = await fetch(API_URL, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                model: MODEL,
                messages: messages,
                stream: true
            })
        });

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }

        hideThinking();

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let fullResponse = '';
        let assistantLine = null;

        while (true) {
            const { done, value } = await reader.read();
            if (done) break;

            const chunk = decoder.decode(value, { stream: true });
            const lines = chunk.split('\n').filter(l => l.trim());

            for (const line of lines) {
                try {
                    const parsed = JSON.parse(line);
                    const delta = parsed.message?.content || '';
                    fullResponse += delta;

                    // Update the assistant line in real-time
                    if (!assistantLine) {
                        assistantLine = addLine('ai', 'AI', fullResponse);
                    } else {
                        // Remove old line, add updated
                        const replacement = addLine('ai', 'AI', fullResponse);
                        assistantLine.replaceWith(replacement);
                        assistantLine = replacement;
                        scrollToBottom();
                    }
                } catch (e) {
                    // Skip non-JSON lines (e.g. keep-alive)
                }
            }
        }

        if (fullResponse) {
            messages.push({ role: 'assistant', content: fullResponse });
        }

        setStatus('AGENTIC CLI v1.0');
    } catch (err) {
        hideThinking();
        addLine('error', 'ERROR', `Connection failed: ${err.message}`);
        setStatus('Connection Error', true);
        console.error(err);
    } finally {
        isProcessing = false;
    }
}

// === INPUT HANDLING ===
function handleInput() {
    const text = inputEl.value.trim();
    if (!text || isProcessing) return;

    inputEl.value = '';
    inputEl.focus();

    // Check for exit commands
    if (text.toLowerCase() === 'exit' || text.toLowerCase() === 'quit') {
        addLine('welcome', 'SYSTEM', 'Session ended. Refresh the page to start a new session.');
        inputEl.disabled = true;
        setStatus('Session Ended');
        return;
    }

    sendMessage(text);
}

// === EVENT LISTENERS ===
inputEl.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') {
        e.preventDefault();
        handleInput();
    }
});

// Ctrl+C handling (clear input or show message)
document.addEventListener('keydown', (e) => {
    if (e.ctrlKey && e.key === 'c') {
        if (isProcessing) {
            // Can't easily abort fetch, but we can show a message
            addLine('welcome', 'SYSTEM', 'Interrupted. You can type a new message.');
            setStatus('AGENTIC CLI v1.0');
            isProcessing = false;
            hideThinking();
        } else {
            inputEl.value = '';
        }
    }
});

// Click on terminal focuses input
document.getElementById('terminal').addEventListener('click', () => {
    inputEl.focus();
});

// === INIT ===
setStatus('AGENTIC CLI v1.0');
console.log('Agentic CLI initialized. Model:', MODEL);

