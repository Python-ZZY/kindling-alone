import epg
import math
import random

class renderers:
	@staticmethod
	def circle(color, radius, alpha):
		surf = epg.Surface((radius * 2, radius * 2), epg.SRCALPHA)
		surf.set_alpha(alpha)
		epg.draw.circle(surf, color, (radius, radius), radius)
		return surf ##TODO:anchor center

class Particle(epg.Sprite):
	def __init__(self, emitter: 'ParticleEmitter'):
		super().__init__()
		self.emitter = emitter
		self.color = emitter.get_color()
		self.pos = emitter.pos + emitter.get_offset()
		self.size = emitter.get_size()
		angle = emitter.get_angle()
		speed = emitter.get_speed()
		self.vel = epg.Vector2(speed * math.cos(angle), speed * math.sin(angle))
		self.size_decay = emitter.get_size_decay()
		self.color_decay = emitter.get_color_decay()
		self.lifetime = emitter.get_lifetime()
		self.birth_time = epg.timer

	def update(self):
		if epg.timer - self.birth_time > self.lifetime:
			self.kill()
			return

		self.vel.y += self.emitter.gravity
		self.vel *= self.emitter.friction
		self.pos += self.vel
		self.size *= self.size_decay
		self.color = (int(self.color[0] * self.color_decay),
					  int(self.color[1] * self.color_decay),
					  int(self.color[2] * self.color_decay))

	def draw(self, screen, offset):
		alpha = int(255 * (epg.timer - self.birth_time) / self.lifetime)
		if self.size <= 0 or alpha <= 0:
			return

		surf = self.emitter.renderer(self.color, self.size, alpha)
		if offset:
			screen.blit(surf, self.pos + offset)
		else:
			screen.blit(surf, self.pos)

class ParticleEmitter(epg.Sprite):
	'''a continuous particle emitter'''
	def __init__(self, pos,
				 colors=None,
				 size=(1,8),
				 angle=(0,6.283),
				 speed=(1.7,5),
				 lifetime=(800,1500),
				 offset_x=(-5,5),
				 offset_y=(-5,5),
				 size_decay=(0.95,0.99),
				 color_decay=(0.92, 0.97),
				 gravity=0,
				 friction=0.95,
				 interval=40,
				 renderer=renderers.circle,
				 randomizer=random.uniform):

		super().__init__()

		self.pos = epg.Vector2(pos)
		self.colors = colors
		self.size = size
		self.lifetime = lifetime
		self.angle = angle
		self.speed = speed
		self.offset_x = offset_x
		self.offset_y = offset_y
		self.size_decay = size_decay
		self.color_decay = color_decay
		self.gravity = gravity
		self.friction = friction
		self.renderer = renderer
		self.randomizer = randomizer

		self.interval = interval
		self._last_emission = 0

		self.particles = epg.sprite.Group()

	def get_color(self):
		return random.choice(self.colors)

	def get_size(self):
		return self.randomizer(self.size[0], self.size[1])

	def get_lifetime(self):
		return random.randint(self.lifetime[0], self.lifetime[1])

	def get_angle(self):
		return random.uniform(self.angle[0], self.angle[1])

	def get_speed(self):
		return self.randomizer(self.speed[0], self.speed[1])

	def get_offset(self):
		return (random.uniform(self.offset_x[0], self.offset_x[1]),
				random.uniform(self.offset_y[0], self.offset_y[1]))

	def get_size_decay(self):
		return random.uniform(self.size_decay[0], self.size_decay[1])

	def get_color_decay(self):
		return random.uniform(self.color_decay[0], self.color_decay[1])

	def emit(self, count=1):
		for _ in range(count):
			self.particles.add(Particle(self))

	def update(self):
		self.particles.update()

		if epg.timer - self._last_emission > self.interval:
			self._last_emission = epg.timer
			self.emit()

	def draw(self, screen, offset=None):
		for particle in self.particles:
			particle.draw(screen, offset)

class ParticleBurst(ParticleEmitter):
	'''a single burst of particles'''
	def update(self):
		self.particles.update()
		if len(self.particles) == 0:
			self.kill()