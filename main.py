import epg
from configs import *
from widgets import *
from sprites import *

class InventoryGrid(epg.AStatic):
    PRIORITY = 10

    def __init__(self, game, item, **kwargs):
        self.game, self.item = game, item

        if item == "vase": item = "item_vase"

        super().__init__(epg.get_image(f"{item}.png"), **kwargs)
        self.hovered_image = self.image.copy()
        self.original_image = self.image
        surf = epg.Surface(self.hovered_image.size, epg.SRCALPHA)
        surf.fill((0, 0, 255, 100))
        self.hovered_image.blit(surf, (0,0))

        self.act(ScaleBy(300, range=(0,1), interp=smooth_interp) >> Clear())

    def events(self, event):
        if event.type == epg.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos) and not (self.manager and self.manager.alive):
                self.game.select_item(self.item)

    def enter(self):
        self.image = self.hovered_image

    def leave(self):
        self.image = self.original_image

class Game(epg.AScene):
    GRID = 64

    def init(self):
        epg.main_game = self
        self.act(FadeIn(1000, cover=False))

        self.set_music("bgm.mp3")
        epg.mixer.music.set_volume(0.7)

        self.all_sprites = epg.sprite.Group()
        self.all_sprites.add(epg.Static(epg.load_image("wall.png").convert(), x=0, y=0))
        self.window = Window(x=630, y=70)
        self.all_sprites.add(self.window)
        self.all_sprites.add(Fireplace(x=115, y=196))
        self.all_sprites.add(Table(x=498, y=320))
        self.all_sprites.add(Saw(x=870, y=420))
        self.all_sprites.add(Vase(topleft=Vase.POS[0]))
        self.all_sprites.add(Radio(topleft=Radio.POS[0]))

        self.wind_sound = epg.mixer.play_sound("wind.mp3", -1)

        self.hovered_sprite = None

        self.init_user_info()
        self.clear_selected_item()

        self.cursor, self.cursor_offset = epg.get_image("hand.png"), epg.Vector2(28,28)
        epg.mouse.set_visible(False)

        n = 2
        surf = epg.Surface((self.GRID * n, self.GRID), epg.SRCALPHA)
        surf.fill((0, 0, 0, 150))
        for i in range(n):
            epg.draw.rect(surf, (255, 255, 255), (i * self.GRID, 0, self.GRID, self.GRID), width=1)
        self.inventory_sprite = epg.Static(surf, x=10, y=10)
        self.all_sprites.add(self.inventory_sprite)

        self.all_inventory_sprites = epg.sprite.Group()

        self.all_event_sprites = epg.sprite.Group()
        for sprite in self.all_sprites:
            if hasattr(sprite, "events"):
                self.all_event_sprites.add(sprite)

        self.all_hoverable_sprites = epg.sprite.Group()
        for sprite in self.all_sprites:
            if hasattr(sprite, "enter"):
                self.all_hoverable_sprites.add(sprite)

    def onexit(self):
        raise SystemExit

    def init_user_info(self):
        self.progress = {"tip_on_item":0,
                         "window_closed":0,
                         "fireplace_lit":0,
                         "table_cleared":[0,0]}
        self.inventory = {}

    def has_item(self, item):
        return self.inventory.get(item, 0)

    def check_hands_full(self):
        if len(self.inventory) >= 2:
            self.talk("My hands can't hold so many things.")
            return True

    def put(self, item_cls, **kw):
        s = item_cls(**kw)
        s.act(FadeIn(300) >> Clear())
        self.all_sprites.add(s)
        self.all_event_sprites.add(s)
        self.all_hoverable_sprites.add(s)
        self.reduce_item(item_cls.NAME)
        if hasattr(s, "put"):
            s.put()

    def gain(self, item, count=1):
        if len(self.inventory) == 0 and self.progress["tip_on_item"] == 0:
            self.progress["tip_on_item"] = 1
            s = epg.AStatic(epg.normal_render("<< Click to use the items", size=28),
                            6*(MoveBy(0, range=(4,0)) >> Delay(500) >> MoveBy(0, range=(-4,0)) >> Delay(500)) >> Kill(), x=148, centery=42)
            self.all_sprites.add(s)

        self.inventory.setdefault(item, 0)
        self.inventory[item] += count

        s = InventoryGrid(self, item, x=self.inventory_sprite.rect.x + self.GRID * (len(self.inventory)-1),
                          y=self.inventory_sprite.rect.y)
        self.all_sprites.add(s)
        self.all_inventory_sprites.add(s)
        self.all_hoverable_sprites.add(s)
        self.all_event_sprites.add(s)

    def reduce_item(self, item, count=1):
        self.inventory[item] -= count
        if self.inventory[item] == 0:
            del self.inventory[item]
            for s in self.all_inventory_sprites.sprites():
                if s.item == item:
                    s.kill()
            for i, s in enumerate(self.all_inventory_sprites):
                s.rect.x = self.inventory_sprite.rect.x + self.GRID * i

    def clear_selected_item(self):
        self.selected_item = None
        self.set_cursor("hand")

    def select_item(self, item):
        if self.selected_item == item:
            self.clear_selected_item()
        else:
            self.selected_item = item
            self.set_cursor(item)

    def set_cursor(self, cursor_name):
        surf = epg.get_image(cursor_name + ".png").convert_alpha()
        self.cursor, self.cursor_offset = surf, epg.Vector2(surf.get_rect().center)

    def talk(self, *dialogue, end_command=None):
        DialogueScene(self, dialogue).run()
        if end_command: end_command()

    def perform(self, difficulty):
        s = TaskScene(self, difficulty)
        s.run()
        return s.result

    def show_tip(self, text, size=30, **kwargs):
        surf = epg.normal_render(text, size=size, **kwargs)
        s = epg.AStatic(surf, (FadeIn(500) >> Delay(500) >> FadeOut(200)) + MoveTo(1200, range=(
        (WIDTH // 2, HEIGHT * 0.65), (WIDTH // 2, HEIGHT * 0.45)
        ), anchor="center") >> Kill(), center=(WIDTH // 2, HEIGHT * 0.65))
        self.all_sprites.add(s)

    def end_game(self, *args):
        self.quit()

    def quit(self):
        super().quit()
        epg.main_game = None

    def events(self, event):
        for sprite in self.all_event_sprites:
            sprite.events(event)

    def update(self):
        self.all_sprites.update()

        # mouse hovering based on priority
        pos = epg.mouse.get_pos()
        priority = 0
        hovered_sprite = None
        for s in self.all_hoverable_sprites:
            if s.rect.collidepoint(pos):
                if s.PRIORITY > priority:
                    priority = s.PRIORITY
                    hovered_sprite = s

        if hovered_sprite != self.hovered_sprite:
            if self.hovered_sprite:
                self.hovered_sprite.leave()
            if hovered_sprite:
                hovered_sprite.enter()
            self.hovered_sprite = hovered_sprite

    def draw(self):
        super().draw()
        self.screen.fill((0, 0, 0))
        for s in self.all_sprites:
            s.draw(self.screen)
        self.screen.blit(self.cursor, epg.mouse.get_pos() - self.cursor_offset)

class Preface(epg.AScene):
    def __init__(self):
        super().__init__()
        self.set_music("bgm.mp3")
        epg.play_sound("wind.mp3")
        self.background = epg.Surface((1000, 600))
        s = epg.normal_render("It's freezing cold today!", size=30)
        self.background.blit(s, s.get_rect(center=self.background.get_rect().center))
        self.act(FadeIn(1000) >> Delay(1800) >> FadeOut(1000) >> self.stage1)

    def onexit(self):
        raise SystemExit

    def talk(self, *dialogue):
        DialogueScene(self, dialogue).run()

    def stage1(self, *args):
        self.background = epg.get_image("bg1.png")
        self.act(FadeIn(1000) >> self.stage2)

    def stage2(self, *args):
        self.talk(
    "A cold so deep, it steals the breath from your lungs.",
    "I awaken, shivering, to a world transformed beyond the cabin walls—a silent kingdom of ice and snow.",
    "Within the hearth, only ashes remain; my store of firewood is spent.")
        self.background = epg.get_image("bg2.png")
        self.act(FadeIn(500) >> self.stage3)

    def stage3(self, *args):
        self.talk("By now, I should have been on the trail to the village, my breath fogging the crisp air as I bartered for fresh logs.",
    "But the blizzard has other designs, weaving a white veil so thick that all paths have vanished.",
    "Now, there is only this shelter, and the desperate arithmetic of survival.",
    "I must kindle a flame before the cold claims its due.")
        self.act(FadeOut(1000) >> self.stage4)

    def stage4(self, *args):
        self.quit()

    def draw(self):
        self.screen.blit(self.background, (0, 0))

class Ending(epg.AScene):
    def __init__(self):
        super().__init__()
        self.set_music("bgm.mp3")
        epg.mixer.music.set_volume(0.5)
        epg.play_sound("fire.mp3", -1)
        self.change_bg("A fragile flame stirs to life in the hearth, its light pushing back the gloom of the snow-laden morning.")
        self.act(FadeIn(1000) >> Delay(2200) >> FadeOut(1000) >> self.stage1)

    def onexit(self):
        raise SystemExit

    def change_bg(self, text, size=20, color="yellow"):
        self.background = epg.Surface((1000, 600))
        s = epg.normal_render(text, size=size, color=color, wraplength=800)
        self.background.blit(s, s.get_rect(center=self.background.get_rect().center))

    def talk(self, *dialogue):
        DialogueScene(self, dialogue).run()

    def stage1(self, *args):
        self.change_bg("As warmth fills the cabin, the howling blizzard outside becomes a force contained, not a fate.")
        self.act(FadeIn(1000) >> Delay(2200) >> FadeOut(1000) >> self.stage2)

    def stage2(self, *args):
        self.change_bg("You have kindled a small, defiant sun—enough heat, and enough hope, to see the day through.")
        self.stage3()

    def stage3(self, *args):
        self.act(FadeIn(2200, cover=False))
        self.background = epg.get_image("bg1.png").convert_alpha()
        w, h = 700, 260
        s = epg.Surface((w, h), epg.SRCALPHA)
        epg.draw.rect(s, (0, 0, 0, 200), (0, 0, w, h), border_radius=10)
        epg.draw.rect(s, (255, 255, 0, 200), (0, 0, w, h), width=1, border_radius=10)
        self.background.blit(s, ((WIDTH - w)//2, (HEIGHT - h)//2))
        s = epg.text_render("Thanks for playing!", color="yellow", size=20)
        self.background.blit(s, s.get_rect(centerx=WIDTH // 2, y=220))
        s = epg.text_render("""\n\nCoding by Python-ZZY
Image: Generated by Doubao AI, Raphael AI
Sound and music: Generated by HaimianYinyue(AI), jsfxr
Font: Made by CopheeMoth in 2021
Special thanks to Deepseek AI""", size=20)
        self.background.blit(s, s.get_rect(center=self.background.get_rect().center))

    def stage4(self, *args):
        self.background = epg.get_image("bg1.png").convert()
        pass

    def draw(self):
        self.screen.blit(self.background, (0, 0))

class MainMenu(epg.AScene):
    def __init__(self):
        Preface().run()
        Game().run()
        Ending().run()
        raise SystemExit

if __name__ == "__main__":
    app = epg.init((WIDTH, HEIGHT),
                   icon=epg.load_image("icon.ico"),
                   caption=APPNAME)
    app.run(MainMenu())
