# Runs the firmware (deck.py + dio.py + dloop.py) on the PC against a fake micro:bit: clock, buttons,
# display, serial, radio. python3 test_deck.py
import builtins
import io
import itertools
import os
import re
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True  # no __pycache__ in the project
SRC = {}
for _name in ('deck.py', 'dio.py', 'dloop.py'):
	with open(os.path.join(HERE, _name)) as _f:
		SRC[_name] = _f.read()


class Stop(BaseException):  # BaseException: the stub's crash handler must not catch it
	pass


class Board:
	def __init__(self, until):
		self.t, self.until = 0, until
		self.events = []  # (time, fn)
		self.printed, self.sent, self.shown, self.sounds = [], [], [], []
		self.rx, self.uart_in = [], b''
		self.radio_on, self.bad_radio, self.crashes = False, 0, 0
		self.held = {'a': [], 'b': []}  # (start, end) windows
		self.pix, self.state = [0] * 25, 'clear'
		self.files = {}  # the board's flash file system

	def at(self, t, fn):
		self.events.append((t, fn))

	def press(self, btn, t, ms=150):
		for b in btn:
			self.held[b].append((t, t + ms))

	def snapshot(self):
		if self.state != 'pix':
			return self.state
		return ':'.join(''.join(str(v) for v in self.pix[r * 5 : r * 5 + 5]) for r in range(5))

	def modules(self):
		bd = self
		m = types.ModuleType('microbit')

		class Image:
			def __init__(self, s=''):
				self.s = s

		Image.YES, Image.NO = Image('YES'), Image('NO')

		class Btn:
			def __init__(self, k):
				self.k = k

			def is_pressed(self):
				return any(a <= bd.t < b for a, b in bd.held[self.k])

		class Display:
			def show(self, img):
				bd.state = img.s

			def clear(self):
				bd.pix, bd.state = [0] * 25, 'clear'

			def set_pixel(self, x, y, v):
				assert 0 <= v <= 9
				bd.pix[y * 5 + x], bd.state = v, 'pix'

			def scroll(self, text, delay=150, wait=True):
				bd.state = 'scroll:' + text

		class Uart:
			def any(self):
				return len(bd.uart_in)

			def read(self):
				d, bd.uart_in = bd.uart_in, b''
				return d

		def sleep(ms):
			bd.shown.append((bd.t, bd.snapshot()))
			bd.t += ms
			for e in [e for e in bd.events if e[0] <= bd.t]:
				bd.events.remove(e)
				e[1]()
			if bd.t > bd.until:
				raise Stop

		def reset():
			bd.crashes += 1
			raise Stop

		m.Image, m.display, m.uart = Image, Display(), Uart()
		m.button_a, m.button_b = Btn('a'), Btn('b')
		m.running_time, m.sleep, m.reset = lambda: bd.t, sleep, reset

		r = types.ModuleType('radio')
		r.config = lambda **k: None

		def on():
			bd.radio_on = True

		def off():
			bd.radio_on = False

		def send(msg):
			if not bd.radio_on:
				bd.bad_radio += 1
			bd.sent.append((bd.t, msg))

		def receive():
			if not bd.radio_on:
				bd.bad_radio += 1  # the real radio raises here
				return None
			return bd.rx.pop(0) if bd.rx else None

		r.on, r.off, r.send, r.receive = on, off, send, receive
		mu = types.ModuleType('music')
		mu.play = lambda notes, wait=True: bd.sounds.append((bd.t, 'attention'))
		mu.pitch = lambda f, d=-1, wait=True: bd.sounds.append((bd.t, 'done'))
		g = types.ModuleType('gc')
		g.mem_free = lambda: 9999
		return {'microbit': m, 'radio': r, 'music': mu, 'gc': g}

	def run(self):
		for name in ('dio', 'dloop'):
			sys.modules.pop(name, None)
		sys.modules.update(self.modules())
		real_print, real_open, files = builtins.print, builtins.open, self.files

		class File(io.StringIO):
			def __init__(self, name, mode='r'):
				self.key, self.w = name, 'w' in mode
				if not self.w and name not in files:
					raise OSError(name)
				super().__init__('' if self.w else files[name])

			def close(self):
				if self.w:
					files[self.key] = self.getvalue()
				super().close()

		builtins.print = lambda *a: self.printed.append((self.t, ' '.join(map(str, a))))
		builtins.open = File
		try:
			exec(compile(SRC['deck.py'], 'deck.py', 'exec'), {})  # the test runs the firmware
		except Stop:
			pass
		finally:
			builtins.print, builtins.open = real_print, real_open
		assert not self.crashes, [p for t, p in self.printed if 'crashed' in p]
		return self

	def last_shown(self, before):
		return [s for t, s in self.shown if t <= before][-1]

	def presses(self):
		return [s for t, s in self.printed if not s.startswith('bitdeck')]


PANEL = '9510000000' + '80000' + '88400' + '50000'
AWAY = '9510000000' + '00000' + '00000' + '50000'  # the G line: what the board on the move shows
FX = '1234567890' * 2 + '01234'


def frame(seq='a', res='-', cue='-', arm='0', panel=PANEL, fast='0'):
	return f'F{panel}{seq}{res}{cue}{arm}{fast}'


def host(bd, schedule, every=500, via='uart', fx=True):
	"""Send frame(**kw) every `every` ms (None: send nothing) plus effect lines; the last started entry wins."""

	def tick(t):
		kw = [k for s, k in schedule if s <= t][-1]
		lines = [] if kw is None else [frame(**kw)] + (['E' + FX] if fx else [])
		if kw is not None and via == 'uart':
			lines.append('G' + frame(**dict(kw, panel=AWAY))[1:])
		for ln in lines:
			if via == 'uart':
				bd.uart_in += (ln + '\r\n').encode()  # as the daemon sends them
			else:
				bd.rx.append(ln)
		if t + every <= bd.until:
			bd.at(t + every, lambda: tick(t + every))

	bd.at(0, lambda: tick(0))


def test_source_is_micropython_1_0():
	for name, src in SRC.items():
		assert not re.search(r'\bf[\'"]', src), name + ': f-string'
		assert ':=' not in src, name + ': walrus'


def test_wired():
	bd = Board(12000)
	host(bd, [(0, {}), (2000, {'arm': '1'}), (4500, {'arm': '1', 'seq': 'b', 'res': 'Y'}), (6000, {'seq': 'c'})])
	bd.press('a', 1000)  # effects: next effect, on the PC
	bd.press('b', 2300)  # inside the 1 s guard after a prompt took over the effects: ignored
	bd.press('b', 4000)  # accept
	bd.press('ab', 6500)  # to the panel
	bd.press('a', 7500)  # audio
	bd.press('ab', 9000, 1200)  # hold: display off
	bd.run()
	assert bd.presses() == ['Na', 'Ba', 'Ac'], bd.presses()
	assert bd.last_shown(900) == '12345:67890:12345:67890:01234', 'effects come from the PC, 9 does not blink'
	assert bd.last_shown(3000).startswith('95100:00000:80000'), 'the prompt shows the panel over the effects'
	assert bd.last_shown(4700) == 'YES', bd.last_shown(4700)
	assert any(m.startswith('E') for t, m in bd.sent), 'effects relayed by radio'
	assert {m[1:26] for t, m in bd.sent if m[0] == 'F'} == {AWAY}, 'the G line goes out as F, the F line stays'
	assert bd.last_shown(12000) == 'clear', bd.last_shown(12000)
	assert bd.bad_radio == 0


def test_prompt_takes_over_the_effects_for_10_s():
	bd = Board(25000)
	host(bd, [(0, {}), (2000, {'arm': '1'})])  # the prompt stays
	bd.run()
	assert bd.last_shown(6000).startswith(('95100', '25100')), bd.last_shown(6000)
	assert bd.last_shown(25000) == '12345:67890:12345:67890:01234', 'back to the effects'


def test_wired_panel_blinks():
	bd = Board(3000)
	host(bd, [(0, {})])
	bd.press('ab', 1000)
	bd.run()
	frames = {s for t, s in bd.shown if t > 1500}
	assert frames == {'95100:00000:80000:88400:50000', '25100:00000:80000:88400:50000'}, frames


def test_remote():
	bd = Board(30000)
	# the prompt at 5 s lands in the radio's off time; the press at 6 s wakes the board and its radio
	host(
		bd,
		[(0, {}), (5000, {'arm': '1', 'cue': 'A'}), (9500, {'arm': '1', 'cue': 'A', 'seq': 'b', 'res': 'y'})],
		via='radio',
	)
	bd.press('b', 6000)  # asleep and not yet armed: only wakes the display
	bd.press('b', 9000)
	bd.run()
	assert bd.bad_radio == 0, 'radio used while off'
	attn = [t for t, s in bd.sounds if s == 'attention']
	assert len(attn) == 1 and 5000 <= attn[0] <= 8000, bd.sounds
	sends = [m for t, m in bd.sent if 6000 <= t < 9600]
	assert sends and set(sends) == {'Ba'}, sends
	assert len(sends) >= 2, 'resends until the PC answers'
	assert not [m for t, m in bd.sent if t > 9600], 'stops once the seq changed'
	assert 'YES' in [s for t, s in bd.shown if 9500 <= t < 10500]
	assert not bd.presses(), bd.presses()


def test_remote_effect_buttons():
	bd = Board(8000)
	host(bd, [(0, {}), (3000, {'seq': 'b'})], via='radio')
	bd.press('b', 500)  # wakes
	bd.press('ab', 1000)  # on batteries the panel is the default: to the effects
	bd.press('a', 2000)
	bd.run()
	assert {m for t, m in bd.sent} == {'Na'}, bd.sent
	assert bd.last_shown(2500) == '12345:67890:12345:67890:01234'


def test_remote_sleeps():
	bd = Board(60000)
	host(bd, [(0, {})], via='radio')
	bd.run()
	assert bd.last_shown(60000) == 'clear'
	assert bd.bad_radio == 0


def test_remote_no_pc():
	bd = Board(15000)
	bd.press('b', 1000)  # wakes; on batteries it shows the panel
	bd.press('b', 12000)
	bd.run()
	assert bd.last_shown(11000) == '00000:00000:00300:00000:00000', bd.last_shown(11000)
	assert 'NO' in [s for t, s in bd.shown if t >= 12000]
	assert not [m for t, m in bd.sent if m[:1] == 'B']


def test_remote_sleeps_when_pc_goes_quiet_during_a_prompt():
	bd = Board(60000)
	host(bd, [(0, {'arm': '1'}), (3000, None)], via='radio')
	bd.press('b', 500)  # wake, so the armed frame is heard
	bd.run()
	assert bd.last_shown(60000) == 'clear'


def test_damaged_lines_are_dropped():
	bd = Board(3000)
	host(bd, [(0, {})])
	bd.at(
		1000,
		lambda: setattr(bd, 'uart_in', bd.uart_in + b'F95100E1234567890123456789012345\nE12x45678901234567890123456\n'),
	)
	bd.run()  # would crash in draw on a non-digit
	assert bd.last_shown(3000) == '12345:67890:12345:67890:01234'


def test_wired_board_without_daemon_shows_no_pc():
	bd = Board(60000)
	host(bd, [(0, {}), (5000, None)])  # daemon stops after 5 s: no effects without it
	bd.run()
	assert bd.last_shown(20000) == '00000:00000:00300:00000:00000', bd.last_shown(20000)
	assert bd.last_shown(60000) == 'clear', 'without the PC it sleeps like a remote'


def test_unplug_shows_panel_and_replug_effects():
	bd = Board(30000)
	host(bd, [(0, {}), (5000, None), (20000, {})])  # serial: plugged in, out at 5 s, back at 20 s
	host(bd, [(0, None), (5000, {})], via='radio')  # the other board's relay
	bd.run()
	assert bd.last_shown(4900) == '12345:67890:12345:67890:01234', 'plugged in: effects'
	assert bd.last_shown(15000)[6:] == '00000:80000:88400:50000', bd.last_shown(15000)
	assert bd.last_shown(30000) == '12345:67890:12345:67890:01234', 'plugged back in: effects'
	assert bd.bad_radio == 0


def test_mode_is_kept_per_role_in_flash():
	bd = Board(6000)
	host(bd, [(0, {})])
	bd.press('ab', 1000)  # plugged in: to the panel
	bd.run()
	assert bd.files == {'mode': '11'}, bd.files
	again = Board(3000)
	again.files = bd.files
	host(again, [(0, {})])
	again.run()
	assert again.last_shown(3000)[6:] == '00000:80000:88400:50000', 'a reset keeps the panel'


def test_bottom_row_blinks_faster_near_a_limit():
	def toggles(fast):
		"""How often the top-left pixel and the last gauge pixel change in 2 s."""
		bd = Board(3000)
		host(bd, [(0, {'panel': '9' + '0' * 22 + '90', 'fast': fast})])
		bd.press('ab', 500)
		bd.run()
		snaps = [s for t, s in bd.shown if t > 1000 and s[0] in '29']
		return [sum(a[i] != b[i] for a, b in itertools.pairwise(snaps)) for i in (0, -2)]

	top, slow = toggles('1')
	top9, quick = toggles('9')
	assert top == top9 and quick > 3 * slow > 0, (top, slow, top9, quick)


if __name__ == '__main__':
	for name, fn in list(globals().items()):
		if name.startswith('test_'):
			fn()
			print('ok', name)
