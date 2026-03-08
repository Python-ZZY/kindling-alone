import pygame as pg
from pygame.mixer import *
import epg
import random

sound_volume = 1.0
current_music = None

class MusicManager:
	def __init__(self, paths, stop=True, rand=True, gpath=epg.get_asset):
		if gpath:
			self.paths = [gpath(p) for p in paths]
		else:
			self.paths = list(paths)
			
		self.id = 0
		
		if rand:
			random.shuffle(self.paths)
		if stop:
			self.change_current_music()
		self.update()

	def change_current_music(self):
		global current_music
		if current_music != self.paths[self.id]:
			pg.mixer.music.stop()
			current_music = self.paths[self.id]

	def update(self):
		if not pg.mixer.music.get_busy():
			self.change_current_music()
			pg.mixer.music.load(current_music)
			pg.mixer.music.play()
			
			self.id += 1
			if self.id == len(self.paths):
				self.id = 0

	def stop(self, fadeout=200):
		pg.mixer.music.fadeout(fadeout)

def set_volume(volume):
	'''Set volume of sounds. It won't change the volume of sound that is playing currently.'''
	global sound_volume
	sound_volume = volume

def play_music(name, *args, gpath=epg.get_asset, **kw):
	if gpath: name = gpath(name)
	music.load(name)
	music.play(*args, **kw)
		
def play_sound(name, *args, volume=None, gpath=epg.get_asset, **kw):
	if gpath: name = gpath(name)
	s = Sound(name)
	s.set_volume(sound_volume if volume is None else volume)
	s.play(*args, **kw)
	return s
