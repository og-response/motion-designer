"""What happens in this shot. Everything else reads this file.
   Frames count from 1. Points are pixels of the frame they are marked in: 0,0 is the top left corner."""
W, H, FPS = 1080, 1920, 24
LAST = 156                      # the last filmed frame that is used: the film is as long as the footage
LENS = 1400.                    # focal length in pixels, as a first guess: long side x (equivalent mm) / 36. The solve corrects it
HEIGHT = 5.                     # metres from the ground to the camera: the only thing a film cannot tell, and it sets how big everything is
GROUND = dict(at=60, area=[(60, 1000), (1020, 1000), (1060, 1880), (20, 1880)])   # flat ground in one frame, as an outline
BURST = (540, 1290)             # where it comes out, in that same frame
SIZE = 1.0                      # how big the beast is: at 1 it stands a little over 5 metres high
FACES = 0.                      # degrees it is turned from the camera
# Where the light of the footage comes from: degrees clockwise from straight ahead of the camera, degrees above the horizon.
SUN = (-96, 27)
# The ice: how thick, how far under its top the water stands, how wide the hole gets, and the blows from below: frame, metres the cracks reach.
ICE = dict(thick=.75, water=.14, hole=6.3)
BLOWS = [(21, 3.6), (34, 6.), (41, 8.)]
WHITE = (60, 560, 1745)         # frame and pixel of something white that lies flat in the sun: snow, paper, a line on the road. All the light is measured from it
# What the camera does when the ground shakes: frame, how hard (1 is a strong jolt). The blows from below, the hands that come down, the roar.
JOLTS = [(21, .45), (34, .6), (41, .9), (78, 1.), (97, 1.1), (126, .5)]
SHAKE = 9.                      # pixels of a jolt of 1; 0 leaves the camera as it was held
ROAR = (119, 153)               # the frames the jaws are open
HAZE = .012                     # how much of the air's colour lies over a thing 10 m away
FRONT = {}                      # real things nearer than the hole, for which the new ones must stop: {"post": {1: [[x, y], ...], 156: [[x, y], ...]}}, the same corners in every frame given
VOICE = []                      # (second, file): what is said over the shot
ROOM = .0                       # how much of the clip's own sound is kept
FONT = None                     # a .ttf for the breakdown's words
# The words of the breakdown. Say only what is true of this clip: the sample lake is a render, a clip of yours is filmed
SPLIT = dict(filmed=("TEST CLIP", "a rendered lake, nothing on it"), track=("1  CAMERA", "solved in 3D from the footage alone"), ice=("2  ICE", "every block is a solid body"), clay=("3  CREATURE", "sculpted and animated in code"), powder=("4  SNOW AND WATER", "carried by moving air"), card=("No AI video.", "The creature, the ice, the water: code."))
