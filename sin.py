import pygame
import math
import pyaudio

# Wanted to use this sine wave to be a different visualizer
width = 500
height = 500

pygame.init()

screen = pygame.display.set_mode((width, height))
clock = pygame.time.Clock()

# Audio Setup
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

def get_audio():
    data = stream.read(CHUNK)
    rms = 0
    for i in range(0, len(data), 2):
        sample = int.from_bytes(data[i:i+2], byteorder='little', signed = True)
        rms += sample * sample
    rms = math.sqrt(rms / (CHUNK / 2))
    return rms

def draw_sine_wave(amp):
    screen.fill((0, 0, 0))
    points = []
    if amp > 10:
        for x in range(width):
            y = height / 2 + int(amp * math.sin(x * 0.02))
            points.append((x, y))
    else:
        points.append((0, height/2))
        points.append((width, height/2))

    pygame.draw.lines(screen, (255, 255, 255),False, points, 2)
    pygame.display.flip()

running = True
amp = 100
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    amp_adjusted = get_audio() / 50
    amp = max(10,amp_adjusted)
    draw_sine_wave(amp)
    clock.tick(60)

pygame.quit()