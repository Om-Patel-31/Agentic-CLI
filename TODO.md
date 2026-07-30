# Project: Agentic CLI Terminal

## Description
Browser-based, offline-first, agentic AI command line interface powered by local GGUF models via Ollama.

## Files

| File | Purpose |
|------|---------|
| `chat.py` | Original Python Ollama CLI client (kept for reference) |
| `index.html` | Futuristic terminal UI layout |
| `style.css` | Dark, neon-terminal aesthetic with CRT-style visuals |
| `script.js` | Browser-based streaming chat client for Ollama API |
| `TODO.md` | This file |

## How to Run

1. Make sure Ollama is running locally (`ollama serve`)
2. Pull the model: `ollama pull codegemma:7b`
3. Open `index.html` in a browser (or use Live Server)

## TODO / Future Ideas

- [ ] Add support for markdown rendering in AI responses
- [ ] Add model selection dropdown
- [ ] Add command history (up/down arrow keys)
- [ ] Add syntax-highlighted code blocks
- [ ] Add copy-to-clipboard button for code blocks

