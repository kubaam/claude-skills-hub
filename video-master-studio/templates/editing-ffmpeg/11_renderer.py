#!/usr/bin/env python3
"""Untrained point-distribution illustration. No training or speech generation."""
import argparse
import math
import os
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from mutagen.mp3 import MP3
import imageio_ffmpeg

W, H = 1280, 720
BG = '#101723'
FG = '#eef3fa'
MUTED = '#aab9ce'
CYAN = '#62dce8'
GOLD = '#ffd477'
COLORS = ['#62dce8', '#ffd477', '#ee91bf', '#96d6a0', '#b8a5ff', '#ffad80']


def font(size):
    # Pillow installations commonly resolve DejaVu by name. Try OS fonts too.
    for name in ('DejaVuSans.ttf', '/System/Library/Fonts/Supplemental/Arial.ttf',
                 '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
                 'C:/Windows/Fonts/arial.ttf'):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        raise RuntimeError('Install a readable TrueType font or use Pillow 10.1+.')


FONTS = {s: font(s) for s in (18, 20, 24, 28, 34, 42)}


def text(draw, xy, value, size=24, fill=FG):
    draw.text(xy, value, font=FONTS[size], fill=fill)


def ease(x):
    x = float(np.clip(x, 0, 1))
    return x * x * (3 - 2 * x)


def window(p, a, b):
    return ease((p - a) / (b - a))


def arrow(draw, start, end, color, width=5):
    start, end = np.array(start, float), np.array(end, float)
    draw.line([tuple(start), tuple(end)], fill=color, width=width)
    delta = end - start
    length = np.linalg.norm(delta)
    if length > 1:
        u = delta / length
        v = np.array([-u[1], u[0]])
        draw.polygon([tuple(end), tuple(end - 14*u + 7*v),
                      tuple(end - 14*u - 7*v)], fill=color)


def plot(draw, points, center, scale, labels=None, radius=4):
    pts = np.asarray(points) * scale + np.asarray(center)
    for i, (x, y) in enumerate(pts):
        color = CYAN if labels is None else COLORS[int(labels[i]) % 6]
        draw.ellipse((x-radius, y-radius, x+radius, y+radius), fill=color)


def panel(draw, box, title):
    draw.rounded_rectangle(box, radius=16, outline='#40516a', width=2)
    text(draw, (box[0]+18, box[1]+15), title, 24)


class Toy:
    def __init__(self):
        angles = np.arange(6) * 2 * np.pi / 6
        self.centers = 2 * np.column_stack((np.cos(angles), np.sin(angles)))
        self.sigma = .18
        data_rng = np.random.default_rng(20261002)
        self.labels = data_rng.integers(0, 6, 240)
        self.clean = self.centers[self.labels] + self.sigma * data_rng.normal(size=(240, 2))
        self.epsilon = data_rng.normal(size=self.clean.shape)
        self.beta = np.linspace(.0005, .12, 120)
        self.alpha = 1 - self.beta
        self.abar = np.cumprod(self.alpha)
        self.corrupted = self.forward(len(self.beta)-1)
        # Separate RNG: neither clean nor corrupted points initialize sampling.
        reverse_rng = np.random.default_rng(937451)
        x = reverse_rng.normal(size=(240, 2))
        self.states = [x.copy()]
        self.means = []
        self.noise_moves = []
        for t in range(len(self.beta)-1, -1, -1):
            eps = self.predict(x, t)
            mean = (x - self.beta[t] / math.sqrt(1-self.abar[t]) * eps) / math.sqrt(self.alpha[t])
            previous = self.abar[t-1] if t else 1.0
            variance = self.beta[t] * (1-previous) / (1-self.abar[t])
            movement = math.sqrt(variance) * reverse_rng.normal(size=x.shape) if t else np.zeros_like(x)
            self.means.append(mean.copy())
            self.noise_moves.append(movement.copy())
            x = mean + movement
            self.states.append(x.copy())

    def forward(self, t):
        a = self.abar[t]
        return math.sqrt(a)*self.clean + math.sqrt(1-a)*self.epsilon

    def predict(self, x, t):
        # Analytic E[epsilon | xt] for the known equal-weight Gaussian mixture.
        # This is an oracle-style predictor, not a trained neural network.
        a = self.abar[t]
        variance = a*self.sigma**2 + 1-a
        scaled_centers = math.sqrt(a)*self.centers
        delta = x[:, None, :] - scaled_centers[None, :, :]
        logits = -np.sum(delta**2, axis=2)/(2*variance)
        weights = np.exp(logits - logits.max(axis=1, keepdims=True))
        weights /= weights.sum(axis=1, keepdims=True)
        residual = x - weights @ scaled_centers
        return math.sqrt(1-a)/variance * residual


def frame(scene, p, toy, width, height):
    im = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(im)
    titles = ['1  Corruption: signal becomes noise',
              '2  Training: predict the known noise',
              '3  Reverse sampling: start from NEW noise',
              '4  Similar distribution, different samples']
    text(d, (44, 28), titles[scene], 42)
    text(d, (44, 91), 'UNTRAINED TOY ILLUSTRATION — hand-designed predictor', 24, GOLD)
    if scene == 0:
        t = min(119, int(window(p, .08, .90)*119))
        # Keep the full seeded point cloud between the title and explanation.
        plot(d, toy.forward(t), (640, 335), 50, toy.labels)
        text(d, (60, 550), 'xt = sqrt(alpha_bar_t) x0 + sqrt(1 - alpha_bar_t) epsilon', 28)
        text(d, (60, 599), f'timestep {t+1}/120    signal weight {math.sqrt(toy.abar[t]):.2f}', 24, MUTED)
        d.rounded_rectangle((60, 643, 1220, 653), radius=5, fill='#29364a')
        d.rounded_rectangle((60, 643, 61+1159*(t+1)/120, 653), radius=5, fill=CYAN)
    elif scene == 1:
        panel(d, (45, 160, 435, 510), 'Input: noisy point + timestep')
        panel(d, (455, 160, 845, 510), 'Known noise vs prediction')
        panel(d, (865, 160, 1235, 510), 'Mean squared error')
        q = window(p, .05, .30)
        clean = np.array([175., 335.])
        noisy = clean + q*np.array([135., -90.])
        d.ellipse((clean[0]-7, clean[1]-7, clean[0]+7, clean[1]+7), fill=MUTED)
        arrow(d, clean, noisy, CYAN)
        d.ellipse((noisy[0]-7, noisy[1]-7, noisy[0]+7, noisy[1]+7), fill=FG)
        text(d, (70, 447), 'Known sampled epsilon', 20, CYAN)
        improve = window(p, .40, .92)
        origin = np.array([530., 390.])
        target = origin + np.array([160., -110.])*window(p, .22, .42)
        error = (1-improve)*np.array([65., 65.]) + np.array([8., 8.])
        prediction = target + error*window(p, .30, .48)
        arrow(d, origin, target, CYAN)
        if p > .30:
            arrow(d, origin, prediction, GOLD)
            d.line([tuple(target), tuple(prediction)], fill='#ee91bf', width=4)
        text(d, (478, 447), 'cyan: target    gold: prediction', 18)
        loss = float(np.mean((error/100)**2))
        d.rectangle((915, 420-220*loss, 1190, 420), fill='#ee91bf')
        text(d, (900, 447), f'MSE = {loss:.3f}', 24)
        text(d, (60, 553), 'Real training: network receives (xt, t); target is sampled epsilon.', 24)
        text(d, (60, 598), 'Arrow improvement is scripted here. No network is trained.', 24, GOLD)
    elif scene == 2:
        u = window(p, .07, .94)*120
        k = min(119, int(u))
        phase = u-k if u < 120 else 1.0
        # Each step visibly separates the mean update and random displacement.
        if phase < .65:
            q = ease(phase/.65)
            x = toy.states[k]*(1-q) + toy.means[k]*q
            action = 'Predict noise, then apply the scaled reverse update'
        else:
            q = ease((phase-.65)/.35)
            x = toy.means[k] + q*toy.noise_moves[k]
            action = 'Add scheduled randomness' if k < 119 else 'Final step: no added randomness'
        plot(d, x, (640, 335), 50)
        text(d, (60, 548), f'Reverse step {min(120,k+1)}/120: {action}', 24)
        text(d, (60, 589), 'mean = (xt - beta_t / sqrt(1 - alpha_bar_t) * predicted_noise)', 20)
        text(d, (60, 622), '       / sqrt(alpha_t);    next = mean + sigma_t * fresh_noise', 20)
        text(d, (60, 660), 'Analytic toy predictor knows the six-group distribution. It is untrained.', 20, GOLD)
    else:
        boxes = [(40, 174, 425, 498), (448, 174, 833, 498), (856, 174, 1240, 498)]
        names = ['Clean toy data', 'Saved forward corruption', 'Independent reverse sample']
        arrays = [toy.clean, toy.corrupted, toy.states[-1]]
        for i, (box, name, points) in enumerate(zip(boxes, names, arrays)):
            panel(d, box, name)
            q = window(p, i*.13, i*.13+.30)
            center = ((box[0]+box[2])/2, 350 + 45*(1-q))
            if q > 0:
                plot(d, points, center, 35*q, toy.labels if i == 0 else None, 3)
        text(d, (65, 535), 'A new sample matches a distribution; it does not restore original points.', 24)
        d.line((160, 600, 1100, 600), fill='#40516a', width=3)
        marker = 160+940*window(p, .43, .82)
        d.ellipse((marker-8, 592, marker+8, 608), fill=CYAN)
        text(d, (65, 627), 'Ho, Jain, Abbeel (2020): DDPM     |     Karpathy: workflow inspiration', 24, MUTED)
        text(d, (65, 664), 'Toy visuals cannot establish trained image quality or generalization.', 20, GOLD)
    if (width, height) != (W, H):
        ratio = min(width/W, height/H)
        resized = im.resize((round(W*ratio), round(H*ratio)), Image.Resampling.LANCZOS)
        canvas = Image.new('RGB', (width, height), BG)
        canvas.paste(resized, ((width-resized.width)//2, (height-resized.height)//2))
        im = canvas
    return im


def render_segment(ffmpeg, audio, destination, duration, scene, toy, args, log):
    count = max(1, math.ceil(duration*args.fps))
    command = [ffmpeg, '-hide_banner', '-loglevel', 'error', '-n',
               '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{args.width}x{args.height}',
               '-r', str(args.fps), '-i', 'pipe:0', '-i', str(audio),
               '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'libx264',
               '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p',
               '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2',
               '-movflags', '+faststart', str(destination)]
    # No -shortest or audio duration limit: attach the entire MP3.
    with log.open('wb') as errors:
        process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=errors)
        try:
            for index in range(count):
                p = min(1., (index/args.fps)/duration)
                process.stdin.write(frame(scene, p, toy, args.width, args.height).tobytes())
            process.stdin.close()
            status = process.wait()
        except BaseException:
            if process.poll() is None:
                process.terminate()
            process.wait()
            raise
    if status:
        raise RuntimeError(f'FFmpeg scene {scene+1} failed: {log.read_text(errors="replace")}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--audio-directory', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--width', type=int, default=1280)
    parser.add_argument('--height', type=int, default=720)
    parser.add_argument('--fps', type=int, default=30)
    args = parser.parse_args()
    if args.width < 640 or args.height < 360 or args.width % 2 or args.height % 2:
        parser.error('Use even dimensions of at least 640 by 360.')
    if not 1 <= args.fps <= 120:
        parser.error('--fps must be between 1 and 120.')
    output = args.output.expanduser().absolute()
    if output.suffix.lower() != '.mp4':
        parser.error('--output must end in .mp4.')
    if os.path.lexists(output):
        parser.error(f'Refusing to replace existing output: {output}')
    audios = [args.audio_directory.expanduser().absolute()/f'scene-{i:02d}.mp3' for i in range(1,5)]
    durations = []
    for audio in audios:
        if not audio.is_file():
            parser.error(f'Missing audio: {audio}')
        duration = float(MP3(audio).info.length)
        if not math.isfinite(duration) or duration <= 0:
            parser.error(f'Invalid audio duration: {audio}')
        durations.append(duration)
    print('Measured scene durations:', ', '.join(f'{d:.3f}s' for d in durations))
    if not 60 <= sum(durations) <= 90:
        print('Note: supplied narration totals outside the suggested 60–90 seconds; preserving full audio.')
    output.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    toy = Toy()
    # All segments, raw-pipe error logs, and concat files stay beside the output.
    with tempfile.TemporaryDirectory(prefix='.diffusion-render-', dir=output.parent) as directory:
        work = Path(directory)
        segments = []
        for scene, (audio, duration) in enumerate(zip(audios, durations)):
            segment = work/f'scene-{scene+1:02d}.mp4'
            print(f'Rendering scene {scene+1}/4 ({duration:.3f}s)', flush=True)
            render_segment(ffmpeg, audio, segment, duration, scene, toy, args, work/f'scene-{scene+1}.log')
            segments.append(segment)
        # Relative, controlled filenames avoid quoting user paths in concat syntax.
        manifest = work/'segments.txt'
        manifest.write_text(''.join(f"file '{s.name}'\n" for s in segments), encoding='utf-8')
        staged = work/'explainer.mp4'
        result = subprocess.run([ffmpeg, '-hide_banner', '-loglevel', 'error', '-n',
                                 '-f', 'concat', '-safe', '1', '-i', str(manifest),
                                 '-map', '0:v:0', '-map', '0:a:0', '-c', 'copy',
                                 '-movflags', '+faststart', str(staged)],
                                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        if result.returncode:
            raise RuntimeError('FFmpeg concatenation failed: '+result.stderr)
        # Atomic no-clobber publication on the same filesystem, including races.
        try:
            os.link(staged, output)
        except FileExistsError:
            raise RuntimeError(f'Refusing to replace output created during rendering: {output}')
    print(f'Created {output}')


if __name__ == '__main__':
    try:
        main()
    except (OSError, RuntimeError, ValueError) as error:
        raise SystemExit(str(error))
