#!/usr/bin/env python3
import os
import sys
import json
import time
import argparse
import signal
import threading
import subprocess
from pathlib import Path

# import sounddevice as sd
# import numpy as np
# from scipy.io.wavfile import write
# from groq import Groq
# import pyperclip



CONFIG_DIR = Path.home() / ".config" / "vibestt"
CONFIG_FILE = CONFIG_DIR / "config.json"
PID_FILE = Path("/tmp/vibestt.pid")
HISTORY_FILE = Path.home() / ".local" / "share" / "vibestt" / "history.log"


# State Flags
STOP_RECORDING = threading.Event()

class ConfigManager:
    def __init__(self):
        self.config = {
            "api_key": None,
            "device_id": None,
            "sample_rate": 44100
        }
        self.load()

    def load(self):
        if CONFIG_FILE.exists():
            try:
                with open(CONFIG_FILE, 'r') as f:
                    self.config = json.load(f)
            except json.JSONDecodeError:
                print(f"Error loading config from {CONFIG_FILE}. Using defaults.")

    def save(self):
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        with open(CONFIG_FILE, 'w') as f:
            json.dump(self.config, f, indent=2)

    def get(self, key):
        return self.config.get(key)
    
    def set(self, key, value):
        self.config[key] = value
        self.save()

def setup_wizard():
    print("\033[1;36m=== VibeSTT Setup ===\033[0m")
    config = ConfigManager()
    
    # API Key
    current_key = config.get("api_key")
    prompt = f"Enter Groq API Key [{current_key if current_key else 'None'}]: "
    api_key = input(prompt).strip()
    if api_key:
        config.set("api_key", api_key)
    elif not current_key:
        print("\033[1;31mError: API Key is required.\033[0m")
        return sys.exit(1)

    # Audio Device Selection
    print("\nScanning audio devices...")
    try:
        import sounddevice as sd
        devices = sd.query_devices()
        input_devices = [d for d in devices if d['max_input_channels'] > 0]
        
        if not input_devices:
            print("\033[1;31mError: No input devices found.\033[0m")
            return sys.exit(1)

        print(f"{'ID':<4} {'Name':<30} {'Channels'}")
        print("-" * 45)
        for i, d in enumerate(devices):
             if d['max_input_channels'] > 0:
                 print(f"{i:<4} {d['name'][:30]:<30} {d['max_input_channels']}")
        
        dev_id = input(f"\nSelect Device ID [{config.get('device_id') or 'Default'}]: ").strip()
        if dev_id:
            try:
                width_id = int(dev_id)
                # Verify it's a valid index
                if 0 <= width_id < len(devices):
                    config.set("device_id", width_id)
                else:
                    print(f"\033[33mInvalid ID. Using default.\033[0m")
            except ValueError:
                 print(f"\033[33mInvalid input. Using default.\033[0m")
        
    except ImportError:
        print("\033[33mWarning: sounddevice not installed. Skipping device selection.\033[0m")
    
    print("\n\033[1;32mSetup Complete!\033[0m")
    print(f"Config saved to {CONFIG_FILE}")

def signal_handler(sig, frame):
    """ Handle the signal to stop recording """
    if sig == signal.SIGUSR1:
        STOP_RECORDING.set()

def record_audio(sample_rate, device_id):
    """ Record audio until STOP_RECORDING is set """
    audio_buffer = []
    
    def callback(indata, frames, time, status):
        if status:
            print(status, file=sys.stderr)
        audio_buffer.append(indata.copy())
    
    try:
        import sounddevice as sd
        import numpy as np
        
        with sd.InputStream(samplerate=sample_rate, device=device_id, channels=1, callback=callback):
            anim_chars = ["🔴  LISTENING.     ", "🔴  LISTENING..    ", "🔴  LISTENING...   "]
            i = 0
            import shutil
            
            while not STOP_RECORDING.is_set():
                if i % 50 == 0: # Update animation every 500ms
                    cols, rows = shutil.get_terminal_size()
                    idx = (i // 50) % len(anim_chars)
                    text = anim_chars[idx]
                    
                    # Vertical Alignment
                    v_pad = (rows - 1) // 2
                    
                    # Horizontal Alignment (Manual calculation to avoid ANSI issues if we added them later, 
                    # but here we color the WHOLE string so center() is tricky with the invisible bytes.
                    # Best to center the raw text, then wrap in color?
                    # Or just calculate padding manually.
                    h_pad = max(0, (cols - len(text)) // 2)
                    
                    # Construct Frame
                    # Move Home, Clear specific lines? No, '2J' clears everything.
                    # To minimize flicker, maybe we shouldn't clear everything every 10ms? nothing changes most of the time.
                    # We only update every 500ms.
                    
                    frame = f"\033[2J\033[H" + ("\n" * v_pad) + (" " * h_pad) + f"\033[1;31m{text}\033[0m"
                    sys.stdout.write(frame)
                    sys.stdout.flush()
                
                time.sleep(0.01)
                i += 1
    except ImportError:
         print("Error: sounddevice or numpy not installed.")
         return None
    except Exception as e:
        print(f"Recording Error: {e}")
        return None

    if not audio_buffer:
        return None
        
    return np.concatenate(audio_buffer, axis=0)

def transcribe(audio_data, sample_rate, api_key):
    """ Transcribe using Groq with in-memory buffer """
    import io
    from scipy.io.wavfile import write
    from groq import Groq
    
    # Convert to in-memory WAV
    byte_io = io.BytesIO()
    write(byte_io, sample_rate, audio_data)
    byte_io.seek(0)
    
    client = Groq(api_key=api_key)
    
    try:
        transcription = client.audio.transcriptions.create(
            file=("audio.wav", byte_io),
            model="whisper-large-v3-turbo",
            response_format="json",
            language="en",
            temperature=0.0
        )
        text = transcription.text
        
        # Save to History
        if text and text.strip():
            try:
                from datetime import datetime
                HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
                with open(HISTORY_FILE, 'a') as f:
                    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    f.write(f"[{timestamp}] {text.strip()}\n")
            except Exception as e:
                print(f"Error saving history: {e}", file=sys.stderr)

        return text
    except Exception as e:
        raise e

def run_ui():
    """ The flashy UI loop running in Ghostty """
    # Set window title for hyprland rules if needed
    sys.stdout.write("\033]0;VibeSTT\007")
    
    # Register Signal Handler
    signal.signal(signal.SIGUSR1, signal_handler)
    
    config = ConfigManager()
    api_key = config.get("api_key")
    device_id = config.get("device_id")
    sample_rate = config.get("sample_rate") or 44100
    
    if not api_key:
        print("\033[1;31m   ❌ ERROR: No API Key   \033[0m".center(40))
        time.sleep(3)
        return

    # Check for lock file
    if PID_FILE.exists():
         # If PID exists, it means we might be the second instance trying to trigger the stop.
         # But wait, run_ui is ONLY called by the spawned ghostty.
         # The "Controller" logic is in main().
         # So if we are here, we are the UI process.
         # We should write our PID.
         pass # Logic handled in main mainly, but let's double check.
         # Actually, main() spawns this. So this is a FRESH process.
         # It should create the lockfile.
    
    # Create lock file with current PID
    with open(PID_FILE, 'w') as f:
        f.write(str(os.getpid()))
    
    try:
        # State 1: Recording
        print("\033[2J\033[H") # Clear screen
        print("\033[?25l") # Hide cursor
        print("\n" * 1) # Vertical padding
        
        # Start recording (Blocking until signal)
        # We need to run record_audio in a way that allows animation, 
        # but record_audio is blocking. 
        # Actually record_audio HAS the loop. We should push animation down there?
        # No, record_audio returns audio_data.
        
        # Let's modify record_audio to handle the animation since it owns the loop.
        # Wait, I cannot change the signature of record_audio easily without breaking other things? 
        # No, it's local.
        
        audio_data = record_audio(sample_rate, device_id)
        
        if STOP_RECORDING.is_set():
            # State 2: Processing
            
            # Processing Animation using Thread
            stop_spinner = threading.Event()
            def spin():
                # Matching "Recording" pulse animation
                anim_chars = ["⏳  PROCESSING.     ", "⏳  PROCESSING..    ", "⏳  PROCESSING...   "]
                i = 0
                import shutil
                while not stop_spinner.is_set():
                    cols, rows = shutil.get_terminal_size()
                    
                    idx = i % len(anim_chars)
                    text = anim_chars[idx]
                    
                    v_pad = (rows - 1) // 2
                    h_pad = max(0, (cols - len(text)) // 2)
                    
                    frame = f"\033[2J\033[H" + ("\n" * v_pad) + (" " * h_pad) + f"\033[1;33m{text}\033[0m"
                    
                    sys.stdout.write(frame)
                    sys.stdout.flush()
                    
                    time.sleep(0.5)
                    i = (i + 1)
            
            spinner_thread = threading.Thread(target=spin)
            spinner_thread.start()
            
            try:
                if audio_data is None or len(audio_data) == 0:
                     raise Exception("No Speech Detected")
                
                text = transcribe(audio_data, sample_rate, api_key)
                
                if text and len(text.strip()) > 0:
                    import pyperclip
                    pyperclip.copy(text)
                else:
                     raise Exception("No Speech Detected")
            finally:
                stop_spinner.set()
                spinner_thread.join()

    except KeyboardInterrupt:
        pass
    except Exception as e:
        print("\033[2J\033[H")
        print("\n" * 1)
        print(f"\033[1;31m   ❌ ERROR: {str(e)}   \033[0m".center(40))
        time.sleep(3)
    finally:
        # Cleanup
        if PID_FILE.exists():
            PID_FILE.unlink()

        print("\033[?25h") # Show cursor

def main():
    parser = argparse.ArgumentParser(description="VibeSTT: Omarchy Ghost Utility")
    parser.add_argument("--setup", action="store_true", help="Run setup wizard")
    parser.add_argument("--ui", action="store_true", help="Run in UI mode (Ghostty)")
    parser.add_argument("--history", action="store_true", help="View transcription history")
    
    args = parser.parse_args()
    
    if args.history:
        if HISTORY_FILE.exists():
            print(f"\033[1;36m=== VibeSTT History ({HISTORY_FILE}) ===\033[0m")
            try:
                # Read last 10 lines
                with open(HISTORY_FILE, 'r') as f:
                    lines = f.readlines()
                    for line in lines[-10:]:
                        print(line.strip())
            except Exception as e:
                print(f"Error reading history: {e}")
        else:
            print("No history found.")
        return

    if args.setup:
        setup_wizard()
    elif args.ui:
        run_ui()
    else:
        # Toggle Logic
        if PID_FILE.exists():
            # Stop Recording
            try:
                with open(PID_FILE, 'r') as f:
                    pid = int(f.read().strip())
                os.kill(pid, signal.SIGUSR1)
            except (ValueError, ProcessLookupError, FileNotFoundError):
                # Stale file or race condition, clean up
                if PID_FILE.exists():
                    PID_FILE.unlink()
        else:
            # Start Recording (Spawn UI)
            cmd = [
                "hyprctl", "dispatch", "exec", 
                "[float;center;size 220 70;noborder] ghostty --class=vibe_ui -e python3 " + str(Path(__file__).absolute()) + " --ui"
            ]
            try:
                subprocess.run(cmd, check=True)
            except FileNotFoundError:
                 print("Error: hyprctl not found. Is Hyprland running?")
            except subprocess.CalledProcessError as e:
                 print(f"Error launching UI: {e}")

if __name__ == "__main__":
    main()
