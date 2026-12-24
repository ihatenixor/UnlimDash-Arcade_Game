import os
import random
import sys
import pygame
import csv

# Assets live next to the script, or next to main.exe when frozen.
# In a PyInstaller build __file__ points at a temp folder that does not
# contain Sounds/Fonts/Assets, so the exe must use its own directory.
if getattr(sys, "frozen", False):
	_app_dir = os.path.dirname(os.path.abspath(sys.executable))
else:
	_app_dir = os.path.dirname(os.path.abspath(__file__))
os.chdir(_app_dir)

from objects import Player, Balls, Dot, Shadow, Particle, Message, BlinkingText, Button

pygame.init()
pygame.display.set_caption("Unlim Dash")
SCREEN = WIDTH, HEIGHT = 512, 800
CENTER = WIDTH //2, HEIGHT // 2

info = pygame.display.Info()
width = info.current_w
height = info.current_h

if width >= height:
	win = pygame.display.set_mode(SCREEN, pygame.NOFRAME)
else:
	win = pygame.display.set_mode(SCREEN, pygame.NOFRAME | pygame.SCALED | pygame.FULLSCREEN)

clock = pygame.time.Clock()
FPS = 60

LIGHT_ORANGE = (252, 185, 76)
LIGHT_PINK = (244, 148, 255)
RED = (201, 4, 17)
LIGHT_GREEN = (84, 240, 123)
BLUE = (114, 159, 242)
PURPLE = (178, 103, 240)
WHITE = (255,255,255)
BLACK = (0,0,0)

clr_list = [PURPLE, LIGHT_ORANGE, LIGHT_GREEN, BLUE]
clr_index = 0
clr = clr_list[clr_index]
title_font = "Fonts/BruceForeverRegular-X3jd2.ttf"
tap_to_play_font = "Fonts/BruceForeverRegular-X3jd2.ttf"
score_font = "Fonts/BruceForeverRegular-X3jd2.ttf"
game_over_font = "Fonts/SportypoReguler-OVGwe.ttf"

unlim = Message(WIDTH-145, 370, 60, "Unlim", title_font, BLACK, win)
dash = Message(145, 420, 60, "Dash", title_font, WHITE, win)
tap_to_play = BlinkingText(WIDTH//2, HEIGHT-60, 20, "Tap To Play", tap_to_play_font, WHITE, win)
game_msg = Message(130, 250, 50, "GAME", game_over_font, RED, win)
over_msg = Message(375, 250, 50, "OVER!", game_over_font, RED, win)
score_text = Message(150, 330, 20, "SCORE", score_font, BLACK, win)
best_text = Message(370, 330, 20, "BEST", score_font, BLACK, win)

# Right edge sits inside the frame, so 100+ no longer draws off the screen.
score_msg = Message(WIDTH-34, 50, 50, "0", score_font, WHITE, win, anchor="midright")
final_score_msg = Message(150, 380, 40, "0", tap_to_play_font, BLACK, win)
high_score_msg = Message(370, 380, 40, "0", tap_to_play_font, BLACK, win)

score_fx = pygame.mixer.Sound('Sounds/point.mp3')
death_fx = pygame.mixer.Sound('Sounds/dead.mp3')
score_page_fx = pygame.mixer.Sound('Sounds/score_page.mp3')

pygame.mixer.music.load('Sounds/menu.mp3')
pygame.mixer.music.play(loops=-1)
pygame.mixer.music.set_volume(0.5)

home_img = pygame.image.load('Assets/homeBtn.png')
replay_img = pygame.image.load('Assets/replay.png')
sound_off_img = pygame.image.load("Assets/soundOffBtn.png")
sound_on_img = pygame.image.load("Assets/soundOnBtn.png")


home_btn = Button(home_img, (40, 40), WIDTH // 4 - 18, 470)
replay_btn = Button(replay_img, (40, 40), WIDTH // 2  - 18, 470)
sound_btn = Button(sound_on_img, (40, 40), WIDTH - WIDTH // 4 - 18, 470)

MAX_RAD = 120
rad_delta = 50

ball_group = pygame.sprite.Group()
dot_group = pygame.sprite.Group()
shadow_group = pygame.sprite.Group()
particle_group = pygame.sprite.Group()
p = Player(win)

ball_positions = [(CENTER[0]-105, CENTER[1]), (CENTER[0]+105, CENTER[1]),
					(CENTER[0]-45, CENTER[1]), (CENTER[0]+45, CENTER[1]),
					(CENTER[0], CENTER[1]-75), (CENTER[0], CENTER[1]+75)]
for index, pos in enumerate(ball_positions):
	if index in (0,1):
		type_ = 1
		inverter = 5
	if index in (2,3):
		type_ = 1
		inverter = 3
	if index in (4,5):
		type_ = 2
		inverter = 1
	ball = Balls(pos, type_, inverter, win)
	ball_group.add(ball)

dot_list = [(CENTER[0], CENTER[1]-MAX_RAD+3), (CENTER[0]+MAX_RAD-3, CENTER[1]),
			(CENTER[0], CENTER[1]+MAX_RAD-3), (CENTER[0]-MAX_RAD+3, CENTER[1])]

clicked = False
num_clicks = 0
player_alive = True
sound_on = True

score = 0
highscore = 0

home_page = True
game_page = False
score_page = False


def play_fx(sound):
	if sound_on and sound is not None:
		sound.play()


def load_highscore():
	best = 0
	for path in ("records/records.csv", "records/records.txt"):
		try:
			with open(path, "r", encoding="utf-8") as f:
				raw = f.read()
		except OSError:
			continue
		for token in raw.replace(";", " ").replace(",", " ").split():
			if token.isdigit():
				best = max(best, int(token))
	return best


def save_highscore(value):
	# Never replace a better score already on disk (the old 'w+' write
	# truncated the file first, then saved the in-memory 0).
	value = max(int(value), load_highscore())
	try:
		os.makedirs("records", exist_ok=True)
		path = "records/records.csv"
		tmp = path + ".tmp"
		with open(tmp, "w", encoding="utf-8", newline="") as f:
			csv.writer(f, delimiter=";").writerow([value])
		os.replace(tmp, path)
	except OSError:
		pass


def note_score():
	global highscore
	if score > highscore:
		highscore = score
		save_highscore(highscore)


def spawn_dot():
	global dot_index, dot, shadow
	dot_index = random.choice([1, 2, 3, 4])
	dot_group.empty()
	shadow_group.empty()
	dot = Dot(*dot_list[dot_index - 1], win)
	dot_group.add(dot)
	shadow = Shadow(dot_index, win)
	shadow_group.add(shadow)


def begin_round():
	global p, score, num_clicks, player_alive, rad_delta, clicked, score_msg
	score = 0
	num_clicks = 0
	player_alive = True
	rad_delta = 50
	# Swallow the click that opened this round so it is not also a dash.
	clicked = True
	p = Player(win)
	score_msg = Message(WIDTH-34, 50, 50, "0", score_font, WHITE, win, anchor="midright")
	dot_group.empty()
	shadow_group.empty()
	particle_group.empty()
	for ball in ball_group:
		ball.reset()
	spawn_dot()


def register_dash():
	"""One dash per visit to the center.

	Extra clicks used to reverse every ring on every event. The fast rings
	then oscillated by a degree or two and the ball walked through the gap.
	"""
	global num_clicks, clr_index, clr
	if not player_alive or rad_delta > 0:
		return
	if not p.set_move(dot_index):
		return
	for ball in ball_group:
		if num_clicks % ball.inverter == 0:
			ball.flip()
	num_clicks += 1
	if num_clicks % 5 == 0:
		clr_index = (clr_index + 1) % len(clr_list)
		clr = clr_list[clr_index]


highscore = load_highscore()

running = True
try:
	while running:
		win.fill(clr)

		for event in pygame.event.get():
			if event.type == pygame.QUIT:
				running = False

			if event.type == pygame.KEYDOWN:
				if event.key == pygame.K_ESCAPE or \
					event.key == pygame.K_q:
					running = False

			if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
				if home_page:
					home_page = False
					game_page = True
					score_page = False
					begin_round()
				elif game_page:
					# One action per physical press. The old handler set
					# `clicked` back to False in the same MOUSEBUTTONDOWN,
					# so the guard never blocked anything.
					if not clicked:
						clicked = True
						register_dash()

			if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
				clicked = False

		if not pygame.mouse.get_pressed()[0]:
			clicked = False

		if home_page:
			for radius in [30, 60, 90, 120]:
				pygame.draw.circle(win, (0,0,0), CENTER, radius, 8)
				pygame.draw.circle(win, (255,255,255), CENTER, radius, 5)

			pygame.draw.rect(win, clr, [CENTER[0]-10, CENTER[1]-MAX_RAD, MAX_RAD+50, MAX_RAD])
			pygame.draw.rect(win, clr, [CENTER[0]-MAX_RAD, CENTER[1]-10, MAX_RAD, MAX_RAD+50])

			unlim.update()
			dash.update()
			tap_to_play.update()

		if score_page:
			game_msg.update()
			over_msg.update()
			score_text.update(shadow=False)
			best_text.update(shadow=False)
			final_score_msg.update(score, shadow=False)
			high_score_msg.update(highscore, shadow=False)
			if home_btn.draw(win):
				home_page = True
				score_page = False
				game_page = False
				score = 0
				score_msg = Message(WIDTH-34, 50, 50, "0", score_font, WHITE, win, anchor="midright")

			if replay_btn.draw(win):
				home_page = False
				score_page = False
				game_page = True
				begin_round()

			if sound_btn.draw(win):
				sound_on = not sound_on

				if sound_on:
					sound_btn.update_image(sound_on_img)
					pygame.mixer.music.unpause()
					if not pygame.mixer.music.get_busy():
						pygame.mixer.music.play(loops=-1)
				else:
					sound_btn.update_image(sound_off_img)
					pygame.mixer.music.pause()
					pygame.mixer.stop()

		if game_page:
			# Shrink once per frame. The old loop subtracted rad_delta four
			# times and the rings jumped, so the intro ended almost immediately.
			if rad_delta > 0:
				rad_delta -= 1

			for radius in (30 + rad_delta, 60 + rad_delta, 90 + rad_delta, 120 + rad_delta):
				pygame.draw.circle(win, (0,0,0), CENTER, radius, 5)

			pygame.draw.rect(win, clr, [CENTER[0]-10, CENTER[1]-MAX_RAD, 20, MAX_RAD*2])
			pygame.draw.rect(win, clr, [CENTER[0]-MAX_RAD, CENTER[1]-10, MAX_RAD*2, 20])

			if rad_delta <= 0:
				p.update(player_alive, clr, shadow_group)
				shadow_group.update()
				ball_group.update()
				dot_group.update()
				particle_group.update()
				score_msg.update(score)

				if player_alive:
					for dot in list(dot_group):
						if p.rect.colliderect(dot.rect):
							dot.kill()
							play_fx(score_fx)
							score += 1
							note_score()

					if pygame.sprite.spritecollide(p, ball_group, False):
						play_fx(death_fx)
						x, y = p.rect.center
						for i in range(20):
							particle = Particle(x, y, WHITE, win)
							particle_group.add(particle)
						player_alive = False
						save_highscore(highscore)
						p.reset()

				if p.can_move and len(dot_group) == 0 and player_alive:
					spawn_dot()

				if not player_alive and len(particle_group) == 0:
					game_page = False
					score_page = True
					dot_group.empty()
					shadow_group.empty()
					for ball in ball_group:
						ball.reset()
					play_fx(score_page_fx)

		pygame.draw.rect(win, WHITE, (0, 0, WIDTH, HEIGHT), 5, border_radius=10)
		clock.tick(FPS)
		pygame.display.update()
finally:
	pygame.quit()
