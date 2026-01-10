# VibeSTT (Omarchy Edition)

<p align="center">
  <img src="assets/readme.gif" alt="VibeSTT Demo" width="800">
</p>

A minimalist, high-performance speech-to-text utility for the Omarchy Linux distribution (Hyprland + Ghostty).

## Features
- **Ghost Utility**: Zero persistent UI. Opens only when needed.
- **Instant Transcription**: Uses Groq (Whisper) for lightning-fast results.
- **Hyprland Native**: Perfect integration with Hyprland window rules.
- **History Log**: Never lose a thought. Automatically saves your transcriptions locally.
- **Zero Config**: Self-managing floating window.

## Installation

### Arch User Repository (Recommended)
You can install VibeSTT directly from the AUR:

```bash
yay -S vibestt
```

After installation, run the setup wizard:
```bash
vibestt --setup
```

### Manual Installation (Development)
1. Clone the repository and install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
   *System dependencies required: `python`, `ghostty`, `wl-clipboard`, `hyprland`.*

2. Run Setup:
   ```bash
   python vibestt.py --setup
   ```

## Configuration

### 1. Get a Groq API Key
VibeSTT uses Groq's super-fast inference API. You will need a standard GROQ Cloud API key.

1. Go to [console.groq.com](https://console.groq.com/keys).
2. Create a new API Key.
3. Copy the key (it starts with `gsk_`).

### 2. Configure VibeSTT
Run the setup command if you haven't already:
```bash
vibestt --setup
```
Paste your API key when prompted. This will save your credentials to `~/.config/vibestt/config.json`.

### 3. Bind to Hyprland
Add this to your `hyprland.conf`:

```ini
bind = SUPER, V, exec, vibestt
```
*(If you installed manually, use `bind = SUPER, V, exec, python3 /path/to/VibeSTT/vibestt.py`)*

## Usage
1. Press `Super+V` (or your bound key).
2. The window appears: **🔴 LISTENING...**
3. Speak your command or sentence.
4. Press `Super+V` again to stop.
5. The window shows **⏳ PROCESSING...** then vanishes.
6. Your text is now in the clipboard. Paste it with `Ctrl+V`.

### View History
VibeSTT automatically saves every transcription to `~/.local/share/vibestt/history.log`.
To view your last 10 transcriptions via the terminal:

```bash
vibestt --history
```

## Troubleshooting
- **No Speech Detected**: Ensure your microphone is unmuted and selected correctly in setup.
- **Error: API Key**: Check your `~/.config/vibestt/config.json` or run `vibestt --setup` again.

## Roadmap 🚀
We have big plans for VibeSTT! Here's what's coming next:

- **Universal Linux Support**: Making VibeSTT work on any distro (GNOME, KDE, etc.), not just Hyprland.
- **Multi-Provider Support**: Bring your own API key (OpenAI, Anthropic, or local Whisper).
- **Translation Mode**: Speak in any language, get English text instantly.
- **Offline Mode**: Optional local inference for maximum privacy when offline.

