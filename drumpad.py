import serial
import threading
import pygame
import time

# ====== CONFIG ======
SERIAL_PORT_ARDUINO = "/dev/ttyACM0"
BAUD_RATE = 115200

# Mapping จาก Arduino -> ไฟล์เสียง
DRUM_MAP = {
    "HIT": "snare.wav",
    "HIT1": "O_hihat.wav",   # ไฮแฮทปิด
    "HIT1-2": "C_hihat.wav",   # ไฮแฮทเปิด
    "HIT3": "tom.wav",
    "HIT4": "tom2.wav",
    "HIT5": "ride.wav",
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

# ====== Play Sound ======
current_channel = 0
hihat_channel = pygame.mixer.Channel(31)

def play_sound(key):
    global current_channel
    if key == "HIT1":   # closed hi-hat
        if hihat_channel.get_busy():
            hihat_channel.stop()
        hihat_channel.play(SOUNDS[key])
    elif key == "HIT1-2":  # open hi-hat
        hihat_channel.play(SOUNDS[key])
    else:
        pygame.mixer.Channel(current_channel).play(SOUNDS[key])
        current_channel = (current_channel + 1) % (pygame.mixer.get_num_channels() - 1)

# ====== Worker อ่าน Serial ======
def serial_worker(port, baud, mapping):
    try:
        ser = serial.Serial(port, baud, timeout=1)
        print(f"Listening on {port} ...")
        while True:
            try:
                line = ser.readline().decode("utf-8", errors="ignore").strip()
                if line in mapping:
                    print(f"Triggered: {line}")
                    play_sound(line)
            except Exception as e:
                print(f"Read error: {e}")
                time.sleep(0.05)
    except Exception as e:
        print(f"Error opening {port}: {e}")
    finally:
        if 'ser' in locals() and ser.is_open:
            ser.close()
            print(f"Serial port {port} closed.")

# ====== Main ======
def main():
    print("Starting drum trigger system...")
    threading.Thread(
        target=serial_worker,
        args=(SERIAL_PORT_ARDUINO, BAUD_RATE, DRUM_MAP),
        daemon=True
    ).start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nProgram terminated by user.")
    finally:
        pygame.mixer.quit()
        print("Pygame mixer quit.")

if __name__ == "__main__":
    main()

