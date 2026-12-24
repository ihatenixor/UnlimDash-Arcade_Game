import pygame
import random
import math

SCREEN = WIDTH, HEIGHT = 512, 800
CENTER = WIDTH //2, HEIGHT // 2
MAX_RAD = 120

pygame.font.init()
pygame.mixer.init()


class Player:
	def __init__(self, win):
		self.win = win
		self.reset()

	def update(self, player_alive, color, shadow_group):
		if player_alive:
			# Bounce at the end of an arm before stepping, so the ball cannot
			# leave the cross or flip direction twice on the same frame.
			if self.x <= CENTER[0] - MAX_RAD or self.x >= CENTER[0] + MAX_RAD or \
				self.y <= CENTER[1] - MAX_RAD or self.y >= CENTER[1] + MAX_RAD:
					if self.dx:
						self.dx *= -1
					elif self.dy:
						self.dy *= -1

					shadow_group.empty()

			self.x += self.dx
			self.y += self.dy

			# Stay on the cross even if a stale velocity leaked onto the other axis.
			if self.index in (1, 3):
				self.x = CENTER[0]
			elif self.index in (2, 4):
				self.y = CENTER[1]

			self.x = max(CENTER[0] - MAX_RAD, min(CENTER[0] + MAX_RAD, self.x))
			self.y = max(CENTER[1] - MAX_RAD, min(CENTER[1] + MAX_RAD, self.y))

			# Snap as soon as the return trip reaches the center. The old check
			# ran before the step, so the ball overshot onto the opposite arm
			# for a frame and could be hit there.
			returned = (
				(self.index == 1 and self.dy > 0 and self.y >= CENTER[1]) or
				(self.index == 2 and self.dx < 0 and self.x <= CENTER[0]) or
				(self.index == 3 and self.dy < 0 and self.y <= CENTER[1]) or
				(self.index == 4 and self.dx > 0 and self.x >= CENTER[0])
			)
			if returned:
				self.reset_pos()
				self.can_move = True

			self.rect = pygame.draw.circle(self.win, (255, 255, 255), (self.x, self.y), 6)
			pygame.draw.circle(self.win, color, (self.x, self.y), 3)

	def set_move(self, index):
		if not self.can_move:
			return False

		self.dx = self.dy = 0
		if index == 1:
			self.dy = -self.vel
		elif index == 2:
			self.dx = self.vel
		elif index == 3:
			self.dy = self.vel
		elif index == 4:
			self.dx = -self.vel
		else:
			# Don't lock the player if the direction is invalid.
			return False

		self.index = index
		self.can_move = False
		return True

	def reset_pos(self):
		self.x = CENTER[0]
		self.y = CENTER[1]
		self.dx = self.dy = 0

	def reset(self):
		self.x = CENTER[0]
		self.y = CENTER[1]
		self.vel = 6

		self.index = None
		self.dx = self.dy = 0
		self.can_move = True
		self.rect = pygame.Rect(self.x - 6, self.y - 6, 12, 12)

class Dot(pygame.sprite.Sprite):
	def __init__(self, x, y, win):
		super(Dot, self).__init__()

		self.x = x
		self.y = y
		self.color = (255, 255, 255)
		self.win = win

		self.rect = pygame.draw.circle(win, self.color, (x,y), 6)

	def update(self):
		pygame.draw.circle(self.win, self.color, (self.x,self.y), 6)
		self.rect = pygame.draw.circle(self.win, self.color, (self.x,self.y), 6)

class ShadowImage:
	def __init__(self):
		self.image = pygame.Surface((10, 100), pygame.SRCALPHA)
		self.image.fill((255, 255, 255, 100))
		self.rect = self.image.get_rect()

	def rotate(self, angle):
		rotated = pygame.transform.rotate(self.image, angle)
		self.rect = rotated.get_rect()
		return rotated


class Shadow(pygame.sprite.Sprite):
	def __init__(self, index, win):
		super(Shadow, self).__init__()

		self.index = index
		self.win = win
		self.color = (255, 255, 255)
		self.shadow = ShadowImage()


		if self.index == 1:
			self.image = self.shadow.rotate(0)
			self.x = CENTER[0] - 5
			self.y = CENTER[1] - MAX_RAD + 10
		if self.index == 2:
			self.image = self.shadow.rotate(90)
			self.x = CENTER[0] + 10
			self.y = CENTER[1] - 5
		if self.index == 3:
			self.image = self.shadow.rotate(0)
			self.x = CENTER[0] - 5
			self.y = CENTER[1] + 10
		if self.index == 4:
			self.image = self.shadow.rotate(-90)
			self.x = CENTER[0] - MAX_RAD + 10
			self.y = CENTER[1] - 5

	def update(self):
		self.win.blit(self.image, (self.x,self.y))

class Balls(pygame.sprite.Sprite):
	def __init__(self, pos, type_, inverter, win):
		super(Balls, self).__init__()

		self.initial_pos = pos
		self.color = (0,0,0)
		self.type = type_
		self.inverter = inverter
		self.win = win
		# A ring must travel this many degrees before it may reverse again.
		# Without it, a click every frame flips dtheta back and forth and the
		# ball jitters in place (the spam "stupor").
		self.min_flip_step = 24
		self.reset()

		self.rect = pygame.draw.circle(self.win, self.color, (self.x,self.y), 6)

	def flip(self):
		if self.moved < self.min_flip_step:
			return False
		self.dtheta *= -1
		self.moved = 0
		return True

	def update(self):
		# Advance first, then draw, so the hitbox matches the pixels on screen.
		# Modulo avoids the old 0/360 wrap, which pinned a ball on one pixel
		# when its direction was flipped every frame.
		self.angle = (self.angle + self.dtheta) % 360
		self.moved += abs(self.dtheta)
		self.x = round(CENTER[0] + self.radius * math.cos(math.radians(self.angle)))
		self.y = round(CENTER[1] + self.radius * math.sin(math.radians(self.angle)))
		self.rect = pygame.draw.circle(self.win, self.color, (self.x, self.y), 6)

	def reset(self):
		self.x, self.y = self.initial_pos
		if self.type == 1:

			if self.x == CENTER[0]-105:
				self.angle = 180
			if self.x == CENTER[0]+105:
				self.angle = 0
			if self.x == CENTER[0]-45:
				self.angle = 180
			if self.x == CENTER[0]+45:
				self.angle = 0

			self.radius = abs(CENTER[0] - self.x) - 3
			self.dtheta = 1

		elif self.type == 2:

			if self.y == CENTER[1] - 75:
				self.angle = 90
			if self.y == CENTER[1] + 75:
				self.angle = 270

			self.radius = abs(CENTER[1] - self.y) - 3
			self.dtheta = -1

		# The first reversal of a round is allowed immediately.
		self.moved = self.min_flip_step


class Particle(pygame.sprite.Sprite):
	def __init__(self, x, y, color, win):
		super(Particle, self).__init__()
		self.x = x
		self.y = y
		self.color = color
		self.win = win
		self.size = random.randint(4,7)
		f = 2
		self.life = 40
		# randrange(-3, 3) includes 0, so some sparks never left the corpse.
		self.x_vel = random.choice((-3, -2, -1, 1, 2, 3)) * f
		self.y_vel = random.choice((-3, -2, -1, 1, 2, 3)) * f
		self.lifetime = 0

	def update (self):
		self.size -= 0.1
		self.lifetime += 1
		if self.lifetime <= self.life and self.size >= 1:
			self.x += self.x_vel
			self.y += self.y_vel
			s = int(self.size)
			pygame.draw.rect(self.win, self.color, (self.x, self.y, s, s))
		else:
			self.kill()


class Message:
	def __init__(self, x, y, size, text, font, color, win, anchor="center"):
		self.win = win
		self.color = color
		self.x, self.y = x, y
		self.anchor = anchor
		if not font:
			self.font = pygame.font.SysFont("Verdana", size)
			anti_alias = True
		else:
			self.font = pygame.font.Font(font, size)
			anti_alias = False
		self.image = self.font.render(text, anti_alias, color)
		self.rect = self._place(self.image)
		self.shadow = self.font.render(text, anti_alias, (54,69,79))
		self.shadow_rect = self._place(self.shadow, 2, 2)

	def _place(self, image, ox=0, oy=0):
		rect = image.get_rect()
		point = (self.x + ox, self.y + oy)
		if self.anchor == "midright":
			rect.midright = point
		else:
			rect.center = point
		return rect

	def update(self, text=None, shadow=True):
		# `if text` treated 0 as "no change", so a round that ended on 0
		# kept the previous score on the game-over screen.
		if text is not None:
			self.image = self.font.render(f"{text}", False, self.color)
			self.rect = self._place(self.image)
			self.shadow = self.font.render(f"{text}", False, (54,69,79))
			self.shadow_rect = self._place(self.shadow, 2, 2)
		if shadow:
			self.win.blit(self.shadow, self.shadow_rect)
		self.win.blit(self.image, self.rect)

class BlinkingText(Message):
	def __init__(self, x, y, size, text, font, color, win):
		super(BlinkingText, self).__init__(x, y, size, text, font, color, win)
		self.index = 0
		self.show = True

	def update(self):
		self.index += 1
		if self.index % 40 == 0:
			self.show = not self.show

		if self.show:
			self.win.blit(self.image, self.rect)

class Button(pygame.sprite.Sprite):
	def __init__(self, img, scale, x, y):
		super(Button, self).__init__()

		self.scale = scale
		self.image = pygame.transform.scale(img, self.scale)
		self.rect = self.image.get_rect()
		self.rect.x = x
		self.rect.y = y

		self.clicked = False

	def update_image(self, img):
		self.image = pygame.transform.scale(img, self.scale)

	def draw(self, win):
		action = False
		pos = pygame.mouse.get_pos()
		pressed = pygame.mouse.get_pressed()[0]

		if pressed and self.rect.collidepoint(pos) and not self.clicked:
			action = True
			self.clicked = True

		# Release counts even if the cursor has left the button. Otherwise
		# the button stayed "held" forever and could never be clicked again.
		if not pressed:
			self.clicked = False

		win.blit(self.image, self.rect)
		return action
