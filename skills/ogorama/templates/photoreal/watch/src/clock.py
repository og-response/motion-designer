"""A watch of 18 000 beats an hour: five ticks a second, and at 75 beats a minute every tick is a sixteenth. Teeth, places, the order of assembly, time in every shot. Millimetres."""
import math, numpy as np
FPS, BEAT, BEATS = 30, 24, 20; N = BEAT * BEATS; S = BEAT / FPS; TAU = 2 * math.pi
R = 15.5                                                            # the main plate
Z = dict(barrel=78, centre=80, centre_p=12, third=75, third_p=10, fourth=70, fourth_p=10, escape=15, escape_p=7)
MOD = dict(bc=.17, ct=.13, tf=.11, fe=.095)
pt = lambda c, r, deg: np.array([c[0] + r * math.cos(math.radians(deg)), c[1] + r * math.sin(math.radians(deg))])
CENTRE = np.zeros(2); BARREL = pt(CENTRE, .17 * 45, 60); FOURTH = np.array([0, -6.6]); THIRD = np.array([4.0339, -4.2366]); ESCAPE = pt(FOURTH, .095 * 38.5, 200)
ER = 2.3; LINE = 150.; PALLET = pt(ESCAPE, ER / math.cos(math.radians(30)), LINE); BALANCE = pt(PALLET, 3.0, LINE); BR = 4.2
AT = dict(barrel=BARREL, centre=CENTRE, third=THIRD, fourth=FOURTH, escape=ESCAPE, pallet=PALLET, balance=BALANCE)
#             part           lands on beat
LAND = dict(plate=.0, barrel=1., centre=1.5, third=2., fourth=2.5, escape=3., pallet=3.5, pallet_bridge=4., train=4.5, barrel_bridge=5., crown=5.75, ratchet=6., balance=7., cock=7.)
SCREWS = [5.25, 5.375, 5.5, 5.625, 6.25, 6.375, 6.5, 6.75, 7.25, 7.5]
START = 8.                                                          # the first tick
SHOTS = [('build', 0, 8), ('wheel', 8, 10), ('lever', 10, 13), ('train', 13, 15.5), ('face', 15.5, 20)]; SLOW, TICK = 40., 11.5; FAST = 22.


def shot(b):
    b = b % BEATS
    for k, (n, a, c) in enumerate(SHOTS):
        if a <= b < c: return k, n, (b - a) / (c - a)


def watch(b, name=None):
    """Seconds the watch has run. The lever is seen 40 times slower, the train 22 times faster."""
    n = name or shot(b)[1]
    if n == 'build': return 0.
    if n == 'lever': return 2. + (b - TICK) * S / SLOW
    if n == 'train': return 4. + (b - 13) * S * FAST
    return (b - START) * S


def swing(t):
    """The balance: it gains its swing in the first second, 280 degrees each way."""
    return math.radians(280) * (1 - math.exp(-max(t, 0) / .45)) * math.sin(TAU * 2.5 * t) if t > 0 else 0.


PIN, SPAN, BANK = .5, 3.0, math.radians(5.)                          # the ruby pin's circle, pallet to balance, how far the lever leans


def fork(phi):
    """The lever's lean for a turn of the balance: the pin sits in the notch and carries it, then leaves it at the banking."""
    if abs(phi) > 1.5: return -math.copysign(BANK, phi)
    return float(np.clip(-math.atan2(PIN * math.sin(phi), SPAN - PIN * math.cos(phi)), -BANK, BANK))


_T = None
def step(t):
    """Ticks passed. Between two of them the wheel leans on a ruby; escape.py has worked out from the contact how it is let go."""
    global _T
    if _T is None: import os; z = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cache', 'escape.npz')); _T = z['phi'], z['even'], z['odd'], float(z['base'])
    t = max(t, 0.); n = math.floor(t / .2 + .5); s = 1 if n % 2 == 0 else -1; return n + _T[3] + float(np.interp(s * swing(t), _T[0], _T[1] if s > 0 else _T[2]))


lever = lambda t: fork(swing(t))


def club(z=15, r=ER):
    """The escape wheel: slender teeth that lean forward, each with a sloping foot that pushes the stones."""
    p = TAU / z; P = [(r - .60, -.12), (r - .30, -.035), (r - .05, .04), (r, -.115), (r - .13, -.135), (r - .27, -.09), (r - .60, -.26)]; return np.array([(a * math.cos((i - b) * p), a * math.sin((i - b) * p)) for i in range(z) for a, b in P])


STONE = np.array([(-.135, .02), (.135, -.10), (.135, .56), (-.135, .56)]); SEAT = [(np.array([s * ER * .5, -ER * .28868]), math.radians(-30 * s)) for s in (-1, 1)]          # both rubies, in the frame of the lever


def mesh(phi, z1, z2, a):
    """Turn of the second wheel when the first stands at phi and the line between them points along a: a tooth in every gap."""
    p = ((a - phi) * z1 / TAU); return a + math.pi - TAU / z2 * (.5 - p)


ang = lambda p, q: math.atan2(q[1] - p[1], q[0] - p[0])
def turns(t):
    """Turn of every wheel from the escape wheel back to the barrel."""
    e = -math.radians(12) * step(t); a = {}; a['escape'] = e; pe = e * 1.; a['fourth'] = mesh(pe, 7, 70, ang(ESCAPE, FOURTH)); a['third'] = mesh(a['fourth'], 10, 75, ang(FOURTH, THIRD)); a['centre'] = mesh(a['third'], 10, 80, ang(THIRD, CENTRE)); a['barrel'] = mesh(a['centre'], 12, 78, ang(CENTRE, BARREL)); return a


def light(b):
    """The room: dark at both ends of the film."""
    b = b % BEATS; return .05 + .95 * float(np.clip(b / .7, 0, 1) ** 1.6 * np.clip((19.9 - b) / 1.4, 0, 1) ** 1.4)


if __name__ == '__main__':
    for k, v in AT.items(): print('%-8s %6.2f %6.2f  from the middle %.2f' % (k, *v, np.linalg.norm(v)))
    a0, a1 = turns(10), turns(70); print('in a minute', {k: round((a1[k] - a0[k]) / TAU, 4) for k in a0}); print('hour hand: the centre wheel turns once in %.1f min' % abs(1 / ((a1['centre'] - a0['centre']) / TAU)))
    print('loop: escape wheel', (12 * 80) % 24)
