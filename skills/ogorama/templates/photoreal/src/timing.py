"""One clock for the picture, the steam, the finish and the sound."""
import numpy as np
FPS, N = 30, 360
CUTS = [0, 63, 147, 222, 276, N]                                  # first frame of every shot
STARTER, FIRE, LAUNCH = 1.25, 2.12, 9.30                          # the starter turns, the engine catches, the clutch bites
_T = [0, 2.10, 2.20, 2.42, 3.10, 3.55, 3.72, 3.95, 4.45, 4.95, 5.55, 5.72, 5.95, 6.35, 6.62, 6.90, 7.30, 7.45, 7.75, 8.6, 9.2, 9.6, 10.6, 10.72, 10.86, 11.9, 12.2]
_R = [0, 0, .42, .62, .20, .13, .55, .78, .22, .13, .13, .60, .66, .16, .62, .97, .30, .30, .82, .96, .90, .84, 1.0, .74, .78, 1.0, 1.0]


def rev(t): return np.interp(t, _T, _R)                           # 0 still, .13 idle, 1 the red line
def push(t):
    """How hard it blows: the engine under load, not just turning."""
    return np.clip(np.interp(t, _T, np.gradient(np.interp(np.linspace(0, 12.2, 600), _T, _R), 12.2 / 599)[np.clip((np.array(_T) / 12.2 * 599).astype(int) + 2, 0, 599)]) * .16, 0, .6) + rev(t) ** 1.3
def way(t): return .10 * np.clip((np.asarray(t, float) - 7.5) / 1.7, 0, 1) ** 2 + 1.85 * np.clip(np.asarray(t, float) - LAUNCH, 0, None) ** 2      # metres driven
def slip(t): return np.interp(t, [6.90, 7.12, 9.2, 10.4, 12.2], [0, 20., 27., 22., 26.])                                                                  # metres a second at the edge of the rear tyres
