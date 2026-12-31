"""One day in sixteen seconds. The clock, the sun, the shots and the lamps: picture and sound both read this."""
import math, numpy as np
FPS, BEAT, BEATS = 30, 24, 20; N = BEAT * BEATS; S = BEAT / FPS          # 75 beats a minute
NORTH, LAT, DECL = -315., 52., 12.                                      # the house looks across the lake to the south-east; the end of April
#        name    beats      hours
SHOTS = [('wide', 0, 4, 4.45, 7.1), ('study', 4, 6, 8.05, 8.72), ('above', 6, 8, 9.8, 14.8), ('living', 8, 11, 14.9, 17.0), ('gold', 11, 13, 17.35, 18.55), ('wide', 13, 20, 18.6, 28.45)]
ON = dict(tower=14., study=14.5, bed=15., living=15.5, dining=16., deck=16.5)
OFF = dict(study=17.75, deck=18., bed=18.25, dining=18.5, tower=18.75, living=19.25)


def shot(b):
    b = b % BEATS
    for k, (n, a, c, h0, h1) in enumerate(SHOTS):
        if a <= b < c: return k, n, (b - a) / (c - a)


def hour(b):
    b = b % BEATS; k, n, u = shot(b); _, a, c, h0, h1 = SHOTS[k]
    if k == 5: return float(np.interp(b, [13, 14, 15, 16, 17, 18, 18.5, 19, 19.5, 20], [18.6, 19.05, 19.45, 19.85, 20.6, 23.6, 25.6, 27.1, 27.95, 28.45]))     # the blue hour takes its time
    return h0 + (h1 - h0) * u


def sun(h):
    """Azimuth from the view axis of the house (+y, clockwise) and height, both in degrees."""
    t, l, d = math.radians((h - 12) * 15), math.radians(LAT), math.radians(DECL); e = math.asin(math.sin(l) * math.sin(d) + math.cos(l) * math.cos(d) * math.cos(t)); a = math.degrees(math.atan2(math.sin(t), math.cos(t) * math.sin(l) - math.tan(d) * math.cos(l))) + 180
    return (a + NORTH) % 360, math.degrees(e)


def sun_dir(h): a, e = map(math.radians, sun(h)); return np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])


def lamp(name, b):
    """0..1: a warm lamp takes a tenth of a second to come up and a little longer to die."""
    b = b % BEATS; up = np.clip((b - ON[name]) / .14, 0, 1); down = np.clip((b - OFF[name]) / .22, 0, 1); return float(up ** 1.5 * (1 - down) ** 2)


if __name__ == '__main__':
    for h in np.arange(4, 21, 1): print('%5.1f  az %4.0f  el %5.1f ' % (h, *sun(h)), sun_dir(h).round(2))
