import epg
from configs import *
from random import *
from epg.action import *
from functools import lru_cache

@lru_cache(3)
def _hit_effect(size):
    surf = epg.Surface(size, epg.SRCALPHA)
    epg.draw.rect(surf, (255, 255, 255), (0, 0, size[0], size[1]), width=4)
    return surf

class TaskScene(epg.Scene):
    def __init__(self, scene, difficulty):
        assert difficulty < 9
        self.scene = scene
        self.difficulty = difficulty
        super().__init__()

    def onexit(self):
        return self.scene.onexit()

    def init(self):
        self.all_sprites = epg.sprite.Group()

        surf = epg.normal_render("Press Space !", size=36)
        self.all_sprites.add(epg.AStatic(surf, FadeIn(400) >> (Delay(500) >> FadeIn(400)) * float("inf"),
                                         centerx=WIDTH // 2, y=100))

        self.bar = epg.Surface((450, 40), epg.SRCALPHA)
        self.bar_rect = self.bar.get_rect(centerx=WIDTH // 2, y=10)
        w = (10 - self.difficulty) / 25 * self.bar.width
        x = randint(50, int(self.bar.width - w - 100))
        self.hit_region = (self.bar_rect.x + x, self.bar_rect.x + x + w)
        self.hit_box_pos = (self.bar_rect.x + x, self.bar_rect.y + 5)

        epg.draw.rect(self.bar, (255, 0, 0), (0, 10, self.bar.width, self.bar.height - 20))
        epg.draw.rect(self.bar, (255, 255, 255), (0, 10, self.bar.width, self.bar.height - 20), width=1)
        epg.draw.rect(self.bar, (0, 255, 0), (x, 5, w, self.bar.height - 10))

        surf = epg.Surface((6, self.bar.height))
        surf.fill((255, 255, 255))
        self.pointer = epg.sprite.AStatic(surf)
        dt = (20 - self.difficulty) * 65
        self.pointer.act((MoveTo(dt, range=(self.bar_rect.midleft, self.bar_rect.midright), anchor="center", interp=smooth_interp) >>
                         MoveTo(dt, range=(self.bar_rect.midright, self.bar_rect.midleft), anchor="center", interp=smooth_interp)) * float("inf"))
        self.all_sprites.add(self.pointer)

        self.hit_count = 0
        self.failed_count = 0
        self.result = False

        self.last_hit = 0

    def events(self, event):
        if event.type == epg.KEYDOWN and event.key == epg.K_SPACE:
            if epg.timer - self.last_hit < 200:
                return

            self.last_hit = epg.timer
            if self.hit_region[0] < self.pointer.rect.centerx < self.hit_region[1]:
                s = epg.AStatic(_hit_effect((self.hit_region[1] - self.hit_region[0], 30)), topleft=self.hit_box_pos)
                s.act(FadeOut(500) + ScaleBy(500, range=(1, 2)) >> Kill())
                self.all_sprites.add(s)
                self.hit_count += 1

                if self.hit_count >= 3:
                    epg.play_sound("succeeded.wav")
                    self.result = True
                    self.scene.show_tip("Succeeded!")
                    self.quit()
                else:
                    epg.play_sound("hit_target.wav")
                    self.scene.show_tip("Well done!", size=24)
            else:
                self.failed_count += 1
                if self.failed_count >= 2:
                    epg.play_sound("failed.wav")
                    self.scene.show_tip("Failed!", color="red")
                    self.quit()
                else:
                    self.scene.show_tip("Missed it!", color="red")

    def really_draw(self):
        self.scene.really_draw()
        super().really_draw()

    def update(self):
        self.all_sprites.update()
        self.scene.update()

    def draw(self):
        self.screen.blit(self.bar, self.bar_rect)
        self.all_sprites.draw(self.screen)

class TextSprite(epg.Sprite):
    def __init__(self, text, color, **kwargs):
        super().__init__()

        self.text = text
        self.color = color
        self.index = 0
        self.finished = False
        self.last_update = epg.timer

        self.image = epg.normal_render("")
        self.rect = self.image.get_rect(**kwargs)

    def update_image(self):
        self.image = epg.normal_render(self.text[:self.index], color=self.color, wraplength=WIDTH - 30)
        if self.index > len(self.text):
            self.finished = True
            self.update = self.updated

    def updated(self):
        pass

    def update(self):
        if epg.timer - self.last_update > 20:
            self.last_update = epg.timer
            self.index += 1
            self.update_image()

class DialogueScene(epg.Scene):
    def __init__(self, scene, dialogue):
        self.scene = scene
        self.dialogue = dialogue

        super().__init__()

    def init(self):
        self.all_sprites = epg.sprite.Group()

        surf = epg.Surface((WIDTH, HEIGHT * 0.2), epg.SRCALPHA)
        surf.fill((0, 0, 0, 180))
        epg.draw.rect(surf, (255, 255, 255), (0, 0, surf.width, surf.height), 1)
        self.background = epg.AStatic(surf, x=0, bottom=HEIGHT)
        self.background.act(FadeIn(800) >> Clear())
        self.all_sprites.add(self.background)

        self.text_pos = (15, HEIGHT - surf.height + 15)
        self.index = -1
        self.text_sprite = None
        self.next()

    def next(self):
        if self.text_sprite and not self.text_sprite.finished:
            self.text_sprite.index = len(self.text_sprite.text) + 1
            return

        self.index += 1
        if self.index >= len(self.dialogue):
            self.quit()
            #self.text_sprite = None
            #self.background.act(Fade(500, range=(255, 100)) >> (lambda *args: self.quit()))
            return

        text = self.dialogue[self.index].split("$")
        if len(text) == 1:
            text.append((255,255,255))
        self.text_sprite = TextSprite(text[0], text[1], topleft=self.text_pos)

    def onexit(self):
        return self.scene.onexit()

    def events(self, event):
        if (event.type == epg.MOUSEBUTTONUP and event.button == 1) or \
                (event.type == epg.KEYUP and event.key == epg.K_SPACE):
            self.next()

    def update(self):
        self.scene.update()
        self.all_sprites.update()
        self.text_sprite.update()

    def really_draw(self):
        self.scene.really_draw()
        super().really_draw()

    def draw(self):
        self.all_sprites.draw(self.screen)
        self.screen.blit(self.text_sprite.image, self.text_sprite.rect)

