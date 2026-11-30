# bitdeck link to the PC: serial and radio lines, the pictures to show, presses. Imported first by deck.py
# (main.py), while the heap is still empty: a V1 compiles each module on the device.
import music
import radio
from microbit import *

frame = None  # last panel picture from the PC, 25 digits
fx = None  # last effects picture from the PC (streamed at frame rate)
fx_t = -99999
seq = '-'  # changes when the accept target changes or a press was handled
cue = None
arm = False  # an agent prompt can be accepted with B
fast = 0  # blink speed of the panel's bottom row: 1-9 over the last 5% of a usage limit, 0 normal
seen_t = -99999  # last panel line from the PC (serial or radio)
host_t = -99999  # last panel line over serial
arm_t = 0
note_t = 0  # YES/NO or a scrolled text owns the display until then
wake_t = 0  # remote: display and radio stay on until then
pending = None  # remote: press waiting for the PC to answer
pend_t = 0
sent_t = 0
radio_on = True
usb = False  # heard the PC over serial in the last 3 s: plugged in, so never sleep
ubuf = b''
bad = 0  # lines dropped as damaged (lost bytes join two lines)


def note(img, ms):
	global note_t
	display.show(img)
	note_t = running_time() + ms


def set_radio(want):
	global radio_on
	if want != radio_on:
		radio_on = want
		radio.on() if want else radio.off()


def handle(ln, wired_line):
	global frame, fx, fx_t, seq, cue, arm, fast, seen_t, host_t, arm_t, pending, note_t, wake_t, bad
	now = running_time()
	k = ln[:1]
	if k in ('E', 'F') and (len(ln) != (26 if k == 'E' else 31) or not (ln[1:26] + ln[30:]).isdigit()):
		bad += 1
	elif k == 'E':
		if wired_line and radio_on:
			radio.send(ln)
		fx, fx_t = ln[1:26], now
	elif k == 'G':
		if wired_line and radio_on:
			radio.send('F' + ln[1:])  # the panel for the board on the move
	elif k == 'F':
		if wired_line:
			host_t = now
			set_radio(True)
		mine = 'YN' if now - host_t < 3000 else 'yn'
		if ln[26] != seq:
			seq = ln[26]
			pending = None
			if ln[27] in mine:
				note(Image.YES if ln[27] == mine[0] else Image.NO, 900)
		if ln[28] != cue:
			if cue is not None and now - host_t > 3000:
				wake_t = now + 30000
				if ln[28] < 'a':
					music.play(['C5:2', 'G5:4'], wait=False)
				else:
					music.pitch(1760, 60, wait=False)
			cue = ln[28]
		a = ln[29] == '1'
		if a and not arm:
			arm_t = now
			wake_t = now + 30000
		arm = a
		fast = int(ln[30])
		frame = ln[1:26]
		seen_t = now
	elif k == 'T' and len(ln) > 2:
		if wired_line and ln[1] == 'r':
			radio.send(ln)
		elif ln[1] == ('w' if now - host_t < 3000 else 'r'):
			display.scroll(ln[2:], delay=110, wait=False)
			note_t = now + 700 * (len(ln) - 1)


def poll(now, woke):
	# Read serial and radio; returns whether the board was awake before this frame's press (woke).
	global ubuf, arm, wake_t, usb
	if uart.any():
		ubuf += uart.read()
		while b'\n' in ubuf:
			ln, ubuf = ubuf.split(b'\n', 1)
			try:
				handle(str(ln, 'ascii').strip(), True)
			except Exception:  # a bad line must not drop the board into the REPL
				pass
		if len(ubuf) > 160:
			ubuf = b''
	wired = now - host_t < 3000
	if usb and not wired:
		wake_t = now + 30000  # unplugged (or the PC went quiet): show the panel a while, then sleep
	usb = wired
	if now - seen_t > 10000:
		arm = False  # the PC went quiet: no prompt to stay awake for
	awake = usb or now < wake_t or arm
	if woke:
		wake_t = now + 30000
	# radio.receive/send raise while the radio is off, so settle it first
	set_radio(awake or woke or pending is not None or now % 4000 < 700)
	while radio_on:
		try:
			m = radio.receive()
		except Exception:  # a corrupt packet raises; skip it
			continue
		if not m:
			break
		if wired and m[:1] in 'ABLNP' and len(m) == 2:
			print(m.lower())
		elif not wired:
			handle(m, False)
	return awake


def press(ch):
	global pending, pend_t, sent_t
	if running_time() - seen_t > 10000:
		note(Image.NO, 900)
	elif running_time() - host_t < 3000:
		print(ch + seq)
	else:
		pending = ch + seq
		pend_t = sent_t = running_time()
		radio.send(pending)


def resend(now):
	global pending, sent_t
	if pending:
		if now - pend_t > 2000:
			pending = None
			note(Image.NO, 900)
		elif now - sent_t > 200:
			sent_t = now
			radio.send(pending)
