import serial
import threading
import pygame
import time

# ====== CONFIG ======
SERIAL_PORT_DRUM = "/dev/ttyACM0"   # กลอง
SERIAL_PORT_CTRL = "/dev/ttyACM1"   # Mode/Volume/BPM
BAUD_RATE = 115200

# Mapping จาก Arduino -> ไฟล์เสียง
DRUM_MAP = {
    "HIT": "snare.wav",
    "HIT1": "O_hihat.wav",   # ไฮแฮทปิด
    "HIT1-2": "C_hihat.wav", # ไฮแฮทเปิด
    "HIT3": "tom.wav",
    "HIT4": "tom2.wav",
    "HIT5": "ride.wav",
    "HIT6": "crash.wav",
    "KICK": "kick.wav"
}

# ====== INIT PYGAME SOUND ======
pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=256)
pygame.mixer.set_num_channels(32)

SOUNDS = {}
for key, filename in DRUM_MAP.items():
    try:
        SOUNDS[key] = pygame.mixer.Sound(filename)
        print(f"Loaded sound for {key}: {filename}")
    except Exception as e:
        print(f"Error loading {filename}: {e}")

# Load metronome sound
try:
    METRONOME = pygame.mixer.Sound("click.wav")  # ไฟล์ติ๊กติ๊ก
except:
    METRONOME = None
    print("Metronome sound not found!")

# ====== Global Variables ======
current_channel = 0
hihat_channel = pygame.mixer.Channel(31)

VOLUME = [50]*6
BPM = 120
MODE = 2

# ====== Play Sound ======
def play_sound(key):
    global current_channel
    if key not in SOUNDS:
        return
    sound = SOUNDS[key]
    # กำหนด volume ตาม drumIndex
    drum_index_map = {"HIT":0, "HIT1":1, "HIT1-2":1, "HIT3":2, "HIT4":3, "HIT5":4, "KICK":5}
    idx = drum_index_map.get(key, 0)
    sound.set_volume(VOLUME[idx]/100.0)
    
    if key == "HIT1":  # closed hi-hat
        if hihat_channel.get_busy():
            hihat_channel.stop()
        hihat_channel.play(sound)
    elif key == "HIT1-2":  # open hi-hat
        hihat_channel.play(sound)
    else:
        pygame.mixer.Channel(current_channel).play(sound)
        current_channel = (current_channel + 1) % (pygame.mixer.get_num_channels() - 1)

# ====== Serial Worker Drum ======
def serial_worker_drum(port, baud, mapping):
    try:
        ser = serial.Serial(port, baud, timeout=1)
        print(f"Listening Drum on {port} ...")
        while True:
            try:
                line = ser.readline().decode("utf-8", errors="ignore").strip()
                if line in mapping:
                    print(f"Triggered: {line}")
                    play_sound(line)
            except Exception as e:
                print(f"Drum read error: {e}")
                time.sleep(0.05)
    except Exception as e:
        print(f"Error opening Drum port {port}: {e}")
    finally:
        if 'ser' in locals() and ser.is_open:
            ser.close()
            print(f"Drum Serial port {port} closed.")

# ====== Serial Worker Ctrl ======
def serial_worker_ctrl(port, baud):
    global VOLUME, BPM, MODE
    try:
        ser = serial.Serial(port, baud, timeout=1)
        print(f"Listening Ctrl on {port} ...")
        while True:
            try:
                line = ser.readline().decode("utf-8", errors="ignore").strip()
                if line.startswith("VOLUME:"):
                    # VOLUME:0=50
                    try:
                        idx_val = line[7:].split("=")
                        idx = int(idx_val[0])
                        val = int(idx_val[1])
                        if 0 <= idx < 6:
                            VOLUME[idx] = val
                            print(f"Volume updated: Drum {idx} = {val}")
                    except:
                        pass
                elif line.startswith("BPM:"):
                    try:
                        BPM = int(line[4:])
                        print(f"BPM updated: {BPM}")
                    except:
                        pass
                elif line.startswith("Mode="):
                    try:
                        MODE = int(line[5:])
                        print(f"Mode updated: {MODE}")
                    except:
                        pass
            except Exception as e:
                print(f"Ctrl read error: {e}")
                time.sleep(0.05)
    except Exception as e:
        print(f"Error opening Ctrl port {port}: {e}")
    finally:
        if 'ser' in locals() and ser.is_open:
            ser.close()
            print(f"Ctrl Serial port {port} closed.")

# ====== Metronome Worker ======
def metronome_worker():
    global BPM
    if METRONOME is None:
        return
    while True:
        if MODE == 1:  # Metronome mode
            METRONOME.play()
            time.sleep(60.0 / BPM)
        else:
            time.sleep(0.1)

# ====== Main ======
def main():
    print("Starting drum system with Ctrl and Metronome...")
    threading.Thread(target=serial_worker_drum, args=(SERIAL_PORT_DRUM, BAUD_RATE, DRUM_MAP), daemon=True).start()
    threading.Thread(target=serial_worker_ctrl, args=(SERIAL_PORT_CTRL, BAUD_RATE), daemon=True).start()
    threading.Thread(target=metronome_worker, daemon=True).start()

    try:
        while True:
            print(f"Mode={MODE}, BPM={BPM}, Volumes={VOLUME}")
            time.sleep(2)
    except KeyboardInterrupt:
        print("\nProgram terminated by user.")
    finally:
        pygame.mixer.quit()
        print("Pygame mixer quit.")

if __name__ == "__main__":
    main()
