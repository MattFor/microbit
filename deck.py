# bitdeck firmware for both boards (micro:bit V1, MicroPython 1.0.1: no f-strings). This is main.py.
# A V1 has ~9 KB free and compiles each module on the device, and main.py compiles whole before its
# first import runs, so it stays a stub: dio.py (link to the PC) loads first while the heap is empty,
# then dloop.py (buttons, drawing, loop). The PC draws everything; see bitdeck.
#   A+B             switch effects / control panel (default: effects plugged in, panel on batteries)
#   hold A+B        display off / on
#   effects:  A, B  next / previous effect
#   panel:    A     switch audio output      B  accept the waiting agent
#             hold B   scroll what is waiting
import dio  # noqa: F401 this order: biggest module first
import dloop
from microbit import reset, sleep

try:
	dloop.run()
except Exception as e:  # a crash must not leave the battery board dead at the REPL
	print('bitdeck crashed:', repr(e))
	sleep(2000)
	reset()
