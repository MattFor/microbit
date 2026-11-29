# bitdeck buttons, drawing and the main loop. Both pictures come from the PC: the panel (dio.frame, 9 =
# blink) and the effects (dio.fx, streamed at frame rate), so the board holds no effect code (V1 RAM).
import gc

import radio
from microbit import *

import dio

held = 0
saw = 0
fired = False


def buttons(now):
	# 'A', 'B', 'X' (A+B) once on release; 'H' (hold A+B) and 'L' (hold B) once while held
	global held, saw, fired
	pa, pb = button_a.is_pressed(), button_b.is_pressed()
	if pa or pb:
		if not held:
			held, saw, fired = now, 0, False
		saw |= (1 if pa else 0) | (2 if pb else 0) | (4 if pa and pb else 0)
		if not fired and now - held > 900 and (saw & 4 or saw == 2):
			fired = True
			return 'H' if saw & 4 else 'L'
		return None
	if held:
		held = 0
		if not fired:
			return 'X' if saw & 4 else 'A' if saw & 1 else 'B'
	return None


def draw(pic, t, now, blink):
	if pic is None or now - t > 3000:
		display.clear()
		display.set_pixel(2, 2, 3)  # no PC
		return
	for i in range(25):
		v = int(pic[i])
		if v == 9 and blink:
			p = 50 * (10 - dio.fast) if i > 19 and dio.fast else 300  # bottom row: faster near a limit
			if now // p % 2:
				v = 2
		display.set_pixel(i % 5, i // 5, v)


def run():
	radio.config(length=64, group=23, channel=83)
	radio.on()
	print('bitdeck up, free', gc.mem_free())
	modes, on = [0, 1], True  # 1 = panel; plugged in, on batteries. A+B flips the current one, kept in flash
	try:
		with open('mode') as f:
			m = f.read()
		modes = [int(m[0]), int(m[1])]
	except Exception:
		pass
	while True:
		now = running_time()
		btn = buttons(now)
		awake = dio.poll(now, btn is not None)
		if not awake:
			btn = None  # remote asleep: the first press only wakes it
		r = 0 if dio.usb else 1
		shows_panel = modes[r] or (
			dio.arm and now - dio.arm_t < 10000 and now - dio.seen_t < 10000
		)  # a new prompt: 10 s
		if btn == 'H':
			on = not on
		elif btn == 'X':
			modes[r] ^= 1
			with open('mode', 'w') as f:
				f.write(str(modes[0]) + str(modes[1]))
		elif btn and on and shows_panel:
			if not (btn == 'B' and not modes[r] and now - dio.arm_t < 1000):  # a prompt just took over the effects
				dio.press(btn)
		elif btn in ('A', 'B') and on:
			dio.press('N' if btn == 'A' else 'P')  # next / previous effect, on the PC
		dio.resend(now)
		if now < dio.note_t:
			pass
		elif not on or (now >= dio.wake_t and not (dio.usb or dio.arm)):
			display.clear()
		elif shows_panel:
			draw(dio.frame, dio.seen_t, now, True)
		else:
			draw(dio.fx, dio.fx_t, now, False)
		sleep(max(5, 50 - (running_time() - now)))
