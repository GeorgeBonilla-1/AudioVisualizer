import pyaudio
import numpy as np
import pygame
import sys
import random
import math
# First version rough draft will delete soon
# -----------------------------
# Audio Setup
# -----------------------------
CHUNK = 1024              # Number of audio frames per buffer
FORMAT = pyaudio.paInt16  # 16-bit audio
CHANNELS = 1              # Mono input
RATE = 44100              # Sampling rate

p = pyaudio.PyAudio()

# Open microphone stream
stream = p.open(format=FORMAT,
                channels=CHANNELS,
                rate=RATE,
                input=True,
                frames_per_buffer=CHUNK)

# -----------------------------
# Pygame Setup
# -----------------------------
pygame.init()
WIDTH, HEIGHT = 1000, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("🎵 Python Music Visualizer (Smooth)")
clock = pygame.time.Clock()

# Colors
BG_COLOR = (10, 10, 20)
# Keep colors inside 0-255
CIRCLE_COLOR = (random.randint(0, 255), random.randint(0, 255), random.randint(0, 255))

# -----------------------------
# Visual parameters (tweak these)
# -----------------------------
NUM_BARS = 15
BAR_MAX_HEIGHT = HEIGHT
# smoothing: attack = how fast it rises; release = how fast it falls
ATTACK = 0.85   # 0..1, higher => reacts faster to increase
RELEASE = 0.20  # 0..1, higher => falls faster (less trailing)
CIRCLE_ATTACK = 0.45
CIRCLE_RELEASE = 0.20

# initialize smoothed state
smoothed_heights = [0.0] * NUM_BARS
smoothed_radius = 50.0

# -----------------------------
# Helper Functions
# -----------------------------
def get_audio_data():
    """Reads a chunk of audio and returns numpy array"""
    data = np.frombuffer(stream.read(CHUNK, exception_on_overflow=False), dtype=np.int16)
    return data

def analyze_audio(data):
    """Returns amplitude and frequency spectrum"""
    # Amplitude (volume)
    amplitude = np.abs(data).mean()

    # Frequency spectrum (FFT)
    fft = np.fft.fft(data)
    freq = np.abs(fft[:len(fft)//2])  # Keep positive frequencies
    return amplitude, freq

def draw_visuals(amplitude, freq):
    """Draws visuals based on amplitude and frequency with smoothing"""
    global smoothed_heights, smoothed_radius

    screen.fill(BG_COLOR)

    # --- circle (smooth) ---
    target_radius = int(np.interp(amplitude, [0, 3000], [50, 300]))
    # choose attack/release depending on target vs current
    if target_radius > smoothed_radius:
        smoothed_radius = smoothed_radius * (1 - CIRCLE_ATTACK) + target_radius * CIRCLE_ATTACK
    else:
        smoothed_radius = smoothed_radius * (1 - CIRCLE_RELEASE) + target_radius * CIRCLE_RELEASE

    pygame.draw.circle(screen, CIRCLE_COLOR, (WIDTH//2, HEIGHT//2), int(smoothed_radius))

    # --- bars ---
    bar_width = WIDTH // NUM_BARS
    # reduce huge FFT spikes by log scaling and small multiplier
    safe_freq = np.log1p(freq) * 5.0
    step = max(1, len(safe_freq) // NUM_BARS)

    # compute raw target heights for each bar
    targets = []
    for i in range(NUM_BARS):
        mag = safe_freq[i * step]
        # map magnitude to 0 .. BAR_MAX_HEIGHT
        h = int(np.interp(mag, [0, 150], [0, BAR_MAX_HEIGHT]))
        targets.append(h)

    # update smoothed heights per-bar with different attack/release
    for i in range(NUM_BARS):
        target = targets[i]
        current = smoothed_heights[i]
        if target > current:
            a = ATTACK
        else:
            a = RELEASE
        smoothed = current * (1 - a) + target * a
        smoothed_heights[i] = smoothed

        # draw bar
        color = (int(100 + i * 1.5) % 255, int(200 - i * 2) % 255, 150)
        x = i * bar_width
        height = int(smoothed_heights[i])
        y = HEIGHT - height
        pygame.draw.rect(screen, color, (x, y, bar_width - 2, height))

        # draw horizontal lines inside the bar (stays inside)
        num_lines = 5
        line_color = (200, 0, 0)
        line_width = 2
        # only draw lines if bar tall enough to contain them
        if height > num_lines * 4:
            for j in range(1, num_lines):
                line_y = y + (height / num_lines) * j
                pygame.draw.line(screen, line_color, (x, line_y), (x + bar_width - 2, line_y), line_width)

    # finalize frame
    pygame.display.flip()

# -----------------------------
# Main Loop
# -----------------------------
print("🎙️  Listening... Speak or play music!")

try:
    while True:
        # Event handling
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                raise KeyboardInterrupt

        # Audio processing
        data = get_audio_data()
        amplitude, freq = analyze_audio(data)

        # Draw visuals
        draw_visuals(amplitude, freq)

        # Control frame rate (stable)
        clock.tick(60)

except KeyboardInterrupt:
    print("\n🛑 Exiting visualizer...")
    stream.stop_stream()
    stream.close()
    p.terminate()
    pygame.quit()
    sys.exit()
