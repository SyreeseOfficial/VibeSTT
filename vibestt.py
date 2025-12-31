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

try:
    import sounddevice as sd
    import numpy as np
    from scipy.io.wavfile import write
    from groq import Groq
    import pyperclip
except ImportError:
    pass # Dependencies will be installed later

CONFIG_DIR = Path.home() / ".config" / "vibestt"
CONFIG_FILE = CONFIG_DIR / "config.json"
PID_FILE = Path("/tmp/vibestt.pid")
WAV_FILE = Path("/tmp/vibestt.wav")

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
        if 'sd' not in globals():
             print("Error: sounddevice not installed.")
             return None

        with sd.InputStream(samplerate=sample_rate, device=device_id, channels=1, callback=callback):
            while not STOP_RECORDING.is_set():
                time.sleep(0.1)
    except Exception as e:
        print(f"Recording Error: {e}")
        return None

    if not audio_buffer:
        return None
        
    return np.concatenate(audio_buffer, axis=0)

def transcribe(audio_data, sample_rate, api_key):
    """ Save WAV and Transcribe using Groq """
    # Save to WAV
    write(WAV_FILE, sample_rate, audio_data)
    
    client = Groq(api_key=api_key)
    
    try:
        with open(WAV_FILE, "rb") as file:
            transcription = client.audio.transcriptions.create(
                file=(WAV_FILE.name, file.read()),
                model="whisper-large-v3-turbo",
                response_format="json",
                language="en",
                temperature=0.0
            )
        return transcription.text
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
        print("\n" * 2) # Vertical padding
        print("\033[1;31m   🔴  LISTENING...   \033[0m".center(40))
        
        # Start recording (Blocking until signal)
        audio_data = record_audio(sample_rate, device_id)
        
        if STOP_RECORDING.is_set():
            # State 2: Processing
            print("\033[2J\033[H")
            print("\n" * 2)
            print("\033[1;33m   ⏳  PROCESSING...   \033[0m".center(40))
            
            if audio_data is None or len(audio_data) == 0:
                 raise Exception("No Speech Detected")
            
            text = transcribe(audio_data, sample_rate, api_key)
            
            if text and len(text.strip()) > 0:
                pyperclip.copy(text)
                # Success! Window closes immediately.
            else:
                 raise Exception("No Speech Detected")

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
        if WAV_FILE.exists():
            WAV_FILE.unlink()
        print("\033[?25h") # Show cursor

def main():
    parser = argparse.ArgumentParser(description="VibeSTT: Omarchy Ghost Utility")
    parser.add_argument("--setup", action="store_true", help="Run setup wizard")
    parser.add_argument("--ui", action="store_true", help="Run in UI mode (Ghostty)")
    
    args = parser.parse_args()
    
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
                "[float;center;size 300 100;noborder] ghostty --class=vibe_ui -e python3 " + str(Path(__file__).absolute()) + " --ui"
            ]
            try:
                subprocess.run(cmd, check=True)
            except FileNotFoundError:
                 print("Error: hyprctl not found. Is Hyprland running?")
            except subprocess.CalledProcessError as e:
                 print(f"Error launching UI: {e}")

if __name__ == "__main__":
    main()
