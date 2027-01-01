"""Nine bars of espresso as a cue sheet: every sound is made by blood-sound, this only says what plays and when. Beats at 120. python cues.py cues.json"""
import json, sys, numpy as np
r = np.random.default_rng(9); C = []
def sfx(bus, id, beat, gain=0., pan=0., vel=.8, dur=0., fi=0., fo=0., seed=None, lead=0.):
    c = dict(kind='sfx', id=id, at_s=max(0., round(beat / 2 - lead, 4)), gain_db=gain, pan=pan, vel=vel, bus=bus, fade_in_s=fi, fade_out_s=fo, max_dur_s=dur)
    if seed is not None: c['seed'] = seed
    C.append(c)
def notes(bus, id, ns, pan=0., **k): C.append(dict(kind='notes', id=id, at_s=0., bus=bus, pan=pan, notes=[dict(offset_s=round(max(0., b / 2 + o), 4), midi=float(m), vel=round(float(v), 3), dur_s=round(d / 2, 4)) for b, m, v, d, o in ns], **k))
def drum(piece, beat, vel): C.append(dict(kind='drum', kit='jazz_brush', piece={'Kick':'kick','Snare':'snare','CrossStick':'cross_stick','BrushSweep':'brush_sweep','HatPedal':'hat_pedal','Ride':'ride'}[piece], at_s=round(max(0., beat / 2 + r.normal(0, .003)), 4), vel=round(float(vel), 3), bus='drums'))

# ---- what the picture does
sfx('birds', 'dawn_chorus', 0, dur=4.2, fo=2.2, pan=-.4, seed=3); sfx('birds', 'dawn_chorus', 31.6, dur=2.2, fi=.8, fo=.3, pan=-.4, seed=8)
sfx('air', 'room_tone', 0, dur=18., fi=.3, fo=.4, seed=2)
for i in range(190):                                                       # beans: wooden knocks, thicker on the beat
    b = 4 + 3.94 * (i + r.random()) / 190; sfx('beans', 'wood_light', b, gain=float(np.clip(r.normal(-9, 4.5), -22, 0)) + 2.5 * (abs(b * 2 % 1) < .1), pan=float(r.uniform(-.7, .7)), vel=float(r.uniform(.25, .9)), dur=.22, fo=.06, seed=100 + i)
sfx('rush', 'hail_storm', 4, dur=2.0, fi=.12, fo=.15, seed=4)
sfx('tamp', 'heavy_thud', 9, vel=.7, seed=5); sfx('tamp', 'wood_heavy', 9, gain=-6, vel=.5, seed=6); sfx('tamp', 'wood_heavy', 9.85, gain=-5, vel=.4, seed=7)
sfx('press', 'leather_creak', 9.05, vel=.5, seed=8); sfx('press', 'fabric_rustle', 10., vel=.5, seed=9)
sfx('metal', 'metal_pipe', 11.05, gain=-10, vel=.35, pan=.1, seed=10); sfx('metal', 'metal_pipe', 12., gain=-3, vel=.6, seed=11)
sfx('lock', 'deadbolt_lock', 12., lead=.311, vel=.8, seed=7); sfx('lock', 'heavy_thud', 12., gain=-3, vel=.5, seed=12)
sfx('pump', 'electric_hum', 12., dur=8.02, fi=.03, fo=.05, pan=.15, seed=13)
for b, g, p in ((16.9, 0, -.15), (17.6, -2, .12), (18.1, -1, .05), (18.35, -3, -.1)): sfx('drips', 'single_drip', b, gain=g, pan=p, vel=.7, seed=int(b * 10))
sfx('pour', 'thick_pour', 18.7, dur=2.8, fi=.35, fo=.6, seed=14); sfx('pour', 'water_pour', 23.4, dur=2.5, fi=.5, fo=.25, seed=15)
sfx('foam', 'bubbles', 24., dur=2.1, fi=.3, fo=.3, seed=16)
sfx('hiss', 'steam_hiss', 28., dur=.9, fo=.55, vel=.6, seed=17); sfx('tamp', 'heavy_thud', 28., gain=-7, vel=.4, seed=18)
sfx('slow', 'single_drip', 0., vel=.9, seed=7)                            # the last drop: taken out and slowed in the mix, as the picture is
for i in range(4): sfx('ring', 'single_drip', 29.8 + .36 * i, gain=-4. * i, pan=.35 * (-1) ** i, vel=.5 - .08 * i, seed=40 + i)

# ---- nine bars of band
B = [([53, 60, 64, 67, 69], 29), ([52, 59, 62, 67, 69], 28), ([50, 57, 60, 64, 65], 26), ([55, 59, 62, 64, 69], 31), ([46, 57, 60, 62, 65], 34), ([48, 58, 60, 64, 69], 24), ([45, 55, 60, 64, 67], 33), ([46, 57, 62, 65, 69], 22), ([53, 60, 64, 67, 72], 29)]
ch, ba, pa = [], [], []; h = lambda s: float(r.normal(0, s)); calm = (0, 4, 7, 8)
for k, (ms, lo) in enumerate(B):
    b = 4 * k; pa += [(b, m, .45, 4.1, 0.) for m in ms[1:]]
    for at, v, d in (((0, .50, 2.2), (2.5, .38, 1.3)) if k not in (4, 7, 8) else ((0, .52, 3.9),)): ch += [(b + at, m, v + h(.025), d, .011 * j + abs(h(.003))) for j, m in enumerate(ms)]
    if k in calm:
        if k in (0, 8): ba.append((b, lo + 12, .55, 3.4, 0.))
        continue
    ba += [(b + at, m, v, d, h(.004)) for at, m, v, d in ((0, lo + 12, .72, 1.35), (1.5, lo + 12, .5, .6), (2.25, lo + 19, .52, .4), (2.75, lo + 24, .58, .65), (3.5, lo + 12 + (B[k + 1][1] - lo) // 2, .55, .45))]
    for a in range(4): drum('Kick', b + a, .50 if a % 2 == 0 else .36)
    for a in (1, 3): drum('CrossStick' if k == 1 else 'Snare', b + a, .40); 
    for a in (0, 2): drum('BrushSweep', b + a, .42)
    for a in np.arange(0, 4, .5): drum('HatPedal' if a % 2 == 1 else 'Ride', b + a + (.06 if a % 1 else 0), (.34 if a % 1 == 0 else .24) + h(.02))
lead = [(3.5, 76, .5), (4, 77, .6), (7.5, 72, .5), (10.5, 76, .5), (11, 74, .55), (11.5, 72, .5), (14.5, 74, .5), (15, 76, .5), (15.5, 79, .6), (16, 81, .62), (19.5, 79, .5), (20, 81, .6), (21.5, 79, .5), (22.5, 76, .5), (24, 79, .6), (25.5, 76, .5), (26.5, 74, .5), (27, 72, .5), (32, 81, .55), (33, 84, .55), (34, 88, .45)]
notes('keys', 'rhodes_mk1', ch); notes('bass', 'upright_bass', ba); notes('pad', 'tape_strings', pa)
notes('vibes', 'vibraphone', [(b, m, v, 1.6, h(.004)) for b, m, v in lead], pan=.2); notes('bells', 'celesta', [(b, m, v, 2.5, 0.) for b, m, v in ((0, 84, .4), (16, 89, .45), (29, 81, .6), (33, 89, .5), (34, 96, .4))], pan=-.2)
drum('Ride', 32, .3)
json.dump(dict(version=1, title='Nine Bars', fps=30., bpm=120., duration_s=18.0, tail_s=0., normalize=False, seed=9, cues=C), open(sys.argv[1], 'w')); print(len(C), 'cues')
