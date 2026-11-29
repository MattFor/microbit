# micro:bit ambient light show (each board runs independently)
#   Effects drift on their own with smooth crossfades, in random order.
#   A      -> crossfade to next effect now
#   B      -> crossfade to previous effect now
#   A + B  -> fade off / fade on
from microbit import *
import math
import random

N = 5
FRAME = 50                      # ms per frame
HOLD_MIN, HOLD_MAX = 7000, 14000  # how long each effect stays (ms)
XFADE = 36                      # crossfade length in frames (~1.8 s)
POWER_STEP = 0.08               # fade in/out speed

DIST = [math.sqrt((i % 5 - 2) ** 2 + (i // 5 - 2) ** 2) for i in range(25)]

cur = random.randint(0, N - 1)
nxt = -1
xf = 0
on = True
level = 0.0
t = 0
buf_a = [0] * 25   # current effect
buf_b = [0] * 25   # incoming effect
drops = []
next_switch = 0


def fade(b, n):
    for i in range(25):
        b[i] = b[i] - n if b[i] > n else 0


# ---------- effects (each draws into the buffer it is given) ----------
def plasma(b):
    for i in range(25):
        x, y = i % 5, i // 5
        v = (math.sin(x * 0.8 + t * 0.12)
             + math.sin(y * 0.7 - t * 0.09)
             + math.sin((x + y) * 0.5 + t * 0.06))
        b[i] = min(9, int((v + 3) * 1.5))


def rain(b):
    global drops
    if t % 2:
        return
    fade(b, 3)
    if random.random() < 0.5:
        drops.append([random.randint(0, 4), 0])
    for d in drops:
        b[d[1] * 5 + d[0]] = 9
        d[1] += 1
    drops = [d for d in drops if d[1] < 5]


def radar(b):
    fade(b, 1)
    a = t * 0.25
    c, s = math.cos(a), math.sin(a)
    for r in (0.6, 1.3, 2.1, 2.8):
        x = int(round(2 + r * c))
        y = int(round(2 + r * s))
        if 0 <= x < 5 and 0 <= y < 5:
            b[y * 5 + x] = 9
    b[12] = 9


def sparkle(b):
    fade(b, 1)
    if random.random() < 0.7:
        b[random.randint(0, 24)] = random.randint(5, 9)


def ripple(b):
    for i in range(25):
        b[i] = int(4.5 + 4.5 * math.sin(DIST[i] * 1.6 - t * 0.3))


EFFECTS = (plasma, rain, radar, sparkle, ripple)


# ---------- transitions ----------
def schedule_next():
    global next_switch
    next_switch = running_time() + random.randint(HOLD_MIN, HOLD_MAX)


def finish_xfade():
    global cur, nxt, buf_a, buf_b
    if nxt >= 0:
        cur = nxt
        nxt = -1
        buf_a, buf_b = buf_b, buf_a


def start_xfade(target):
    global nxt, xf, drops
    finish_xfade()
    target %= N
    if target == cur:
        return
    nxt = target
    xf = 0
    for i in range(25):
        buf_b[i] = 0
    if nxt == 1:
        drops = []
    schedule_next()


def random_other():
    n = random.randint(0, N - 2)
    return n + 1 if n >= cur else n


def render():
    if nxt >= 0:
        k = xf / XFADE
        k = k * k * (3 - 2 * k)          # smoothstep easing
    else:
        k = 0.0
    rows = []
    for y in range(5):
        row = ''
        for x in range(5):
            i = y * 5 + x
            v = (buf_a[i] * (1 - k) + buf_b[i] * k) * level
            row += str(min(9, int(v + 0.5)))
        rows.append(row)
    display.show(Image(':'.join(rows)))


# ---------- non-blocking buttons ----------
held = False
saw_a = saw_b = saw_both = False


def poll_buttons():
    """Returns 'A', 'B' or 'AB' once, on release."""
    global held, saw_a, saw_b, saw_both
    pa, pb = button_a.is_pressed(), button_b.is_pressed()
    if pa or pb:
        if not held:
            held = True
            saw_a = saw_b = saw_both = False
        saw_a = saw_a or pa
        saw_b = saw_b or pb
        saw_both = saw_both or (pa and pb)
        return None
    if held:
        held = False
        if saw_both:
            return 'AB'
        return 'A' if saw_a else 'B'
    return None


print('fx ready')
schedule_next()

while True:
    start = running_time()

    btn = poll_buttons()
    if btn == 'AB':
        on = not on
    elif btn and on:
        start_xfade((nxt if nxt >= 0 else cur) + (1 if btn == 'A' else -1))

    # master brightness fade for power on/off
    if on and level < 1:
        level = min(1.0, level + POWER_STEP)
    elif not on and level > 0:
        level = max(0.0, level - POWER_STEP)

    if level > 0:
        EFFECTS[cur](buf_a)
        if nxt >= 0:
            EFFECTS[nxt](buf_b)
            xf += 1
            if xf >= XFADE:
                finish_xfade()
        elif on and running_time() >= next_switch:
            start_xfade(random_other())
        render()
        t += 1
    else:
        display.clear()
        schedule_next()

    elapsed = running_time() - start
    sleep(max(5, FRAME - elapsed))
