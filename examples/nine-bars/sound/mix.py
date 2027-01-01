"""Balance the parts blood-sound rendered: a level for each, one small kitchen around the noises, the last drop slowed like its picture. python mix.py stems out.wav"""
import sys, wave, subprocess, re, numpy as np
def rd(p):
    w = wave.open(p); n, c, b = w.getnframes(), w.getnchannels(), w.getsampwidth(); d = w.readframes(n)
    x = np.frombuffer(d, 'u1').reshape(-1, 3).astype('i4') if b == 3 else None
    x = ((x[:, 0] | x[:, 1] << 8 | x[:, 2] << 16) ^ 0x800000) - 0x800000 if b == 3 else np.frombuffer(d, '<i2').astype('i4') * 256
    return x.reshape(-1, c) / 8388608., w.getframerate()
SR = 48000; M = 18 * SR; t = np.arange(M) / SR; db = lambda g: 10 ** (g / 20); r = np.random.default_rng(3)
def stem(n): x, sr = rd('%s/%s.wav' % (sys.argv[1], n)); return np.pad(x, ((0, max(0, M - len(x))), (0, 0)))[:M]
def rms(x, g): e = np.sqrt(np.convolve((x ** 2).mean(1), np.ones(2400) / 2400, 'same')); a = e > e.max() * .1; return x * db(g) / np.sqrt((x[a] ** 2).mean())
def peak(x, g): return x * db(g) / np.abs(x).max()
env = lambda b, g: np.interp(t * 2, b, g)[:, None]
wide = lambda x, k: x.mean(1, keepdims=True) + (x - x.mean(1, keepdims=True)) * k
def shelf(x, f0, g): F = np.fft.rfftfreq(M, 1 / SR); w = 1 + (db(g) - 1) / (1 + (np.log2((F + 1) / f0) / .9) ** 4); return np.fft.irfft(np.fft.rfft(x, axis=0) * w[:, None], M, axis=0)
dry = wide(shelf(rms(stem('keys'), -24), 260, -4), 2.2) + rms(stem('bass'), -23) + wide(rms(stem('pad'), -35), 1.8) * env([0, 15, 17, 27, 28, 36], [.8, .8, 1.3, 1, 1.6, 1.4]) + rms(stem('vibes'), -29) + peak(stem('bells'), -19) + wide(peak(stem('drums'), -8), 1.6)
pump = rms(stem('pump'), -31); pump = np.tanh(pump * 12) / 12 * env([12, 12.1, 13, 14.3, 16, 20, 28], [0, 1, .85, 1.1, .6, .4, .4])
d = stem('slow')[:int(.45 * SR)]; K = 4; k = np.arange(len(d) * K) / K; slow = np.zeros((M, 2)); a = int(14.5 * SR); q = np.stack([np.interp(k, np.arange(len(d)), d[:, c]) for c in (0, 1)], 1); slow[a:a + len(q)] = q
fx = rms(stem('air'), -56) + rms(stem('birds'), -38) + peak(stem('beans'), -9.5) + rms(stem('rush'), -38) + peak(stem('tamp'), -10) + rms(stem('press'), -29) + peak(stem('metal'), -21) + peak(stem('lock'), -7.5) + pump + peak(stem('drips'), -14) + rms(stem('pour'), -27.5) + rms(stem('foam'), -36) + rms(stem('hiss'), -33) + peak(slow, -8) + peak(stem('ring'), -18)
n = int(.9 * SR); e = np.arange(n) / SR; f = np.fft.rfftfreq(M + n, 1 / SR); ir = r.normal(size=(n, 2)) * (np.exp(-e * 8) * np.clip(e / .004, 0, 1))[:, None]; ir /= np.sqrt((ir ** 2).sum(0)); tone = 1 / (1 + (150 / (f + 1)) ** 4) / (1 + (f / 6000) ** 2)
wet = np.stack([np.fft.irfft(np.fft.rfft(fx[:, c], M + n) * np.fft.rfft(ir[:, c], M + n) * tone, M + n)[:M] for c in (0, 1)], 1)
mix = (dry + fx + .28 * wet) * (np.clip(t / .004, 0, 1) * np.clip((18 - t) / .3, 0, 1))[:, None]
def put(p, x): w = wave.open(p, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes()); w.close()
def lufs(p): s = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', p, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr; return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', s)[-1]), float(re.findall(r'Peak:\s+(-?[\d.]+)', s)[-1])
def soft(x, c=.80, k=.55): a = np.abs(x); return np.where(a < k, x, np.sign(x) * (k + (c - k) * np.tanh((a - k) / (c - k))))     # straight below k, rounded off under c
g = .5 / np.abs(mix).max()
for _ in range(5): y = soft(mix * g); put(sys.argv[2], y); L, P = lufs(sys.argv[2]); g *= db(-14. - L)
print('LUFS %.1f peak %.1f dBTP, rounded %.3f%% of samples' % (L, P, 100 * (np.abs(mix * g) > .55).mean()))
