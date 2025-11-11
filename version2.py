import pyaudio
import numpy as np
import pygame
import sys
import random

# -----------------------------
# Audio Setup
# -----------------------------
CHUNK = 1024
FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 44100

p = pyaudio.PyAudio()
stream = p.open(format=FORMAT,
                channels=CHANNELS,
                rate=RATE,
                input=True,
                frames_per_buffer=CHUNK)

# -----------------------------
# Pygame Setup
# -----------------------------
pygame.init()
WIDTH, HEIGHT = 500, 200
screen_width, screen_height = 1100, 500
screen = pygame.display.set_mode((screen_width, screen_height))
pygame.display.set_caption("Equalizer Visualizer")
clock = pygame.time.Clock()

# Grid setup
cols = 20  # number of equalizer bars
rows = 20  # number of stacked tiles
tile_width = WIDTH // cols
tile_height = HEIGHT // rows

# Radio Frame Setup
frame = pygame.image.load("stereo_frame.png").convert_alpha()
frame = pygame.transform.scale(frame, (screen_width, screen_height))

# Visualizer offset (adjust these to position the visualizer inside your frame)
VISUALIZER_OFFSET_X = 300  # Adjust based on your frame's inner area
VISUALIZER_OFFSET_Y = 150  # Adjust based on your frame's inner area

# Colors
BG_COLOR = np.array([5, 10, 20])
BAR_COLOR = (8, 128, 14)
TOP_COLOR = (235, 227, 9)

# smoothing constants
ATTACK = 0.3
RELEASE = 0.10

# height smoothing state
smoothed_heights = [0] * cols


# -----------------------------
# Audio Functions
# -----------------------------
def get_audio_data():
    data = np.frombuffer(stream.read(CHUNK, exception_on_overflow=False), dtype=np.int16)
    return data


def analyze_audio(data):
    fft = np.fft.fft(data)
    freq = np.abs(fft[:len(fft) // 2])
    return freq


# -----------------------------
# Drawing Functions
# -----------------------------
def draw_equalizer(freq):
    global smoothed_heights

    # Split the frequencies into equal chunks for each column
    step = len(freq) // cols

    for i in range(cols):
        # average frequency magnitude for this band
        band = freq[i * step: (i + 1) * step]
        mag = np.mean(band)

        # scale magnitude to grid height
        height = int(np.interp(mag, [0, 2000], [0, rows]))

        # Smooth the height (attack = faster up, release = slower down)
        if height > smoothed_heights[i]:
            smoothed_heights[i] = smoothed_heights[i] * (1 - ATTACK) + height * ATTACK
        else:
            smoothed_heights[i] = smoothed_heights[i] * (1 - RELEASE) + height * RELEASE

        for j in range(int(smoothed_heights[i])):
            # Apply offset to position bars inside the frame
            x = VISUALIZER_OFFSET_X + i * tile_width + 2
            y = VISUALIZER_OFFSET_Y + HEIGHT - (j + 1) * tile_height
            rect = pygame.Rect(x, y, tile_width - 4, tile_height - 2)

            pos = j / rows

            # Base color (yellow-green gradient)
            if pos < 0.5:
                r, g, b = 255 * (pos * 2), 255, 0
            else:
                r, g, b = 255, 255 * (1 - (pos - 0.5) * 2), 0

            # Fade to background near bottom
            if smoothed_heights[i] > 0:
                blend = (j / smoothed_heights[i]) ** 1.8  # power controls fade strength
            else:
                blend = 0
            color = (blend) * BG_COLOR + (1 - blend) * np.array([r, g, b])
            color = tuple(color.astype(int))
            pygame.draw.rect(screen, color, rect)


# -----------------------------
# Main Loop
# -----------------------------

try:
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                raise KeyboardInterrupt

        screen.fill(BG_COLOR)

        # Draw Frame FIRST (so it's in the background)
        screen.blit(frame, (0, 0))

        # Draw visualizer on top
        data = get_audio_data()
        freq = analyze_audio(data)
        draw_equalizer(freq)

        pygame.display.flip()

        clock.tick(30)

except KeyboardInterrupt:
    stream.stop_stream()
    stream.close()
    p.terminate()
    pygame.quit()
    sys.exit()