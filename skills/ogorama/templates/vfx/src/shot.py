"""What happens in this shot. Everything else reads this file.
   Frames count from 1. Points are pixels of the frame a plane is marked in: 0,0 is the top left corner."""
import numpy as np

W, H, FPS = 1080, 1920, 24
LAST = 72                       # the last filmed frame that is used
END = 150                       # the film's last frame: from LAST on the room is held and the hand goes on moving
LENS = 1400.                    # focal length in pixels: long side x (equivalent mm) / 36. A phone's 1x is 24 to 26 mm

# Flat things to follow. quad: top left, top right, bottom right, bottom left, in frame `at`; corners may lie outside.
# below: how far the thing goes on under its quad, in its own heights (a laptop's keyboard): new light falls behind it.
# edges: also measure the sides in every frame: for a lit picture whose own content moves. until: the last frame it is in sight.
PLANES = {
    "screen": dict(at=1, quad=[(160, 1010), (900, 960), (930, 1440), (185, 1500)]),
    "wall": dict(at=72, quad=[(330, 560), (1470, 590), (1462, 1236), (322, 1228)], edges=True),
}
PICTURE = "wall"                # the plane whose picture is replaced; None to leave everything as filmed
OPENS = 44                      # the frame the new picture opens in, from the point where the last thing lands

# What leaves one plane and lands on another: (u, v) from 0 to 1 across each.
# size: pixels wide at the start, at its biggest, at the end. arc: how far it swings out on the way. hide: what it leaves
# behind is wiped off the plane, (u0, v0, u1, v1).
TRAVEL = [
    dict(a="screen", p=(.16, .30), b="wall", q=(.16, .30), leave=5, land=36, size=(96, 300, 110), arc=(-60, -330), hide=(.06, .14, .26, .46)),
    dict(a="screen", p=(.50, .30), b="wall", q=(.46, .30), leave=8, land=40, size=(96, 260, 110), arc=(90, -420), hide=(.40, .14, .60, .46)),
    dict(a="screen", p=(.84, .30), b="wall", q=(.30, .55), leave=6, land=44, size=(96, 480, 150), arc=(-50, -120), hide=(.74, .14, .94, .46)),
]
# What stands between the camera and the new things, as outlines in frame LAST; they cover the water.
FRONT = []
# Water that comes over the lower side of the picture. None for a shot without it. Start it after LAST: the camera has to rest.
# distance: metres to the wall. floor: the pixel row where wall and floor meet. rise: metres the room fills.
WATER = None                    # dict(start=92, distance=2., floor=1700, rise=.35, detail=184)


def idle(u, v):
    """The picture before anything lands on it: linear light, blue green red. u runs to the picture's width / height."""
    return np.float32((.115, .040, .016)) * (1.1 - .5 * np.hypot(u - .9, v - .5))[..., None]


def picture(t, u, v):
    """The new picture, t seconds after it opens. Change this, or put its frames into film/0001.png and on."""
    s = np.clip(.5 + .5 * np.sin(7 * u + 1.2 * t) * np.cos(6 * v - .8 * t), 0, 1)[..., None]
    return np.float32((.10, .32, .16)) * s + np.float32((.05, .16, .62)) * (1 - s)


ROOM = 0.                       # how loud the footage's own sound stays. 0 when a film, a song or a talk of somebody else is in it
VOICE = []                      # [(3.2, "audio/line.wav")]: seconds, file
FONT = ""                       # a .ttf for the breakdown's words
BLUR = []                       # planes whose filmed picture belongs to somebody else: out of focus in the breakdown
SPLIT = {                       # the breakdown's words
    "filmed": ("What was filmed", "three seconds, one take"), "track": ("Follow the camera", "every flat thing, to a pixel"), "clean": ("Clean the screens", "what will move goes first"),
    "things": ("Fly the things in", "modelled and moved in Blender"), "water": ("Pour the water", "solved, then lit by the picture"), "card": ("Made by code", "")}
