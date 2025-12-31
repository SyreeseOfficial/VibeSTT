# VibeSTT (Omarchy Edition)

A minimalist, high-performance speech-to-text utility for the Omarchy Linux distribution (Hyprland + Ghostty).

## Features
- **Ghost Utility**: Zero persistent UI. Opens only when needed.
- **Instant Transcription**: Uses Groq (Whisper) for lightning-fast results.
- **Hyprland Native**: Perfect integration with Hyprland window rules.
- **Zero Config**: Self-managing floating window.

## Installation

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
   *System dependencies required: `python`, `ghostty`, `wl-clipboard`, `hyprland`.*

2. Run Setup:
   ```bash
   python vibestt.py --setup
   ```
   Follow the prompts to enter your Groq API Key and select your microphone.

3. Bind to Hyprland:
   Add this to your `hyprland.conf`:
   ```ini
   bind = SUPER, V, exec, python3 /path/to/VibeSTT/vibestt.py
   ```

## Usage
1. Press `Super+V` (or your bound key).
2. The window appears: **🔴 LISTENING...**
3. Speak your command or sentence.
4. Press `Super+V` again to stop.
5. The window shows **⏳ PROCESSING...** then vanishes.
6. Your text is now in the clipboard. Paste it with `Ctrl+V`.

## Troubleshooting
- **No Speech Detected**: Ensure your microphone is unmuted and selected correctly in setup.
- **Error: API Key**: Check your `~/.config/vibestt/config.json`.
