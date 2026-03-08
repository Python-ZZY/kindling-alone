import epg
from configs import *
from random import *
from epg.action import *

class GameSprite(epg.AStatic):
    NAME = NotImplemented
    STATE = None
    PRIORITY = 1

    def __init__(self, **kwargs):
        self.state = self.STATE
        super().__init__(epg.get_image(self.get_path()), **kwargs)
        self.game = epg.main_game
        self.init()

    def get_path(self):
        return self.NAME + ".png" if self.state is None else f"{self.NAME}_{self.state}.png"

    def init(self):
        pass

    def switch_state(self, state):
        self.state = state
        self.image = epg.get_image(f"{self.NAME}_{self.state}.png")
        self.act(FadeIn(300) >> Clear())

    def click(self):
        pass

    def enter(self):
        if not (self.manager and self.manager.alive):
            self.image = get_image_with_edge(self.get_path())
            return True

    def leave(self):
        self.image = epg.get_image(self.get_path())

    def events(self, event):
        if event.type == epg.MOUSEBUTTONUP and event.button == 1:
            if self.game.hovered_sprite == self and \
                    self.rect.collidepoint(event.pos) and not (self.manager and self.manager.alive):
                self.game.set_cursor("hand")
                self.click()
                self.game.clear_selected_item()

class Item(GameSprite):
    PRIORITY = 2

    def click(self):
        if self.game.check_hands_full():
            return

        if self.game.selected_item == None:
            epg.play_sound("pick.wav")
            self.game.gain(self.NAME)
            self.act(ScaleBy(300, range=(1, 0.2), interp=smooth_interp) >> Kill())

class Window(GameSprite):
    NAME = "window"
    STATE = "open"

    def init(self):
        self.window_frame = epg.get_image("window_frame.png")
        self.snowy = Snowy(self.rect.x + 49, self.rect.y + 32)

    def switch_state(self):
        if self.state == "open":
            def close():
                if self.game.perform(2):
                    self.game.progress["window_closed"] = 1
                    self.state = "closed"
                    self.game.wind_sound.set_volume(0.4)

            if self.game.progress["window_closed"] == 1:
                self.state = "closed"
                self.game.wind_sound.set_volume(0.4)
            else:
                self.game.talk("It's too cold outside.", "I think I should close the window.",
                               end_command=close)
        else:
            self.state = "open"
            self.game.wind_sound.set_volume(1)

        super().switch_state(self.state)

    def click(self):
        match self.game.selected_item:
            case None:
                self.switch_state()
                epg.play_sound("window.wav")

    def update(self):
        super().update()
        self.snowy.update()

    def draw(self, screen):
        super().draw(screen)
        self.snowy.draw(screen)
        if self.state == "closed":
            screen.blit(self.window_frame, self.rect.topleft)

class Snowy(epg.Sprite):
    def __init__(self, x, y):
        super().__init__()

        self.orig_image = epg.Surface((115, 150 * 2), epg.SRCALPHA)
        self.orig_image.fill((0, 0, 0, 0))

        self.orig_rect = self.orig_image.get_frect()
        self.rect = epg.Rect((x, y, self.orig_rect.width, self.orig_rect.height//2))
        self.current_y = 0

        for i in range(randint(18, 24)):
            epg.draw.circle(
                self.orig_image, (255, 255, 255),
                (randint(3, self.orig_image.width-3), randint(3, self.orig_image.height//2-3)), 2)

        s = self.orig_image.subsurface((0, 0, self.orig_image.width, self.orig_image.height//2)).copy()
        self.orig_image.blit(s, (0, self.orig_image.height//2))

        self.update()

    def update(self):
        self.current_y -= 0.7
        if self.current_y <= 0:
            self.current_y = self.orig_rect.height - self.rect.height

        self.image = self.orig_image.subsurface((0, self.current_y, self.rect.width, self.rect.height))

class Fireplace(GameSprite):
    NAME = "fireplace"

    def init(self):
        self.fire_sprite = None

    def click(self):
        match self.game.selected_item:
            case None:
                self.game.talk("The fireplace is full of ashes and won't light up.", "I need to get some firewood, but where can I find it?")
            case "firewood":
                if self.game.progress["fireplace_lit"]:
                    return

                self.game.talk("Now I have enough firewood.", "Let's light it.")
                if not self.game.perform(6):
                    return

                if self.game.window.state != "closed":
                    self.game.talk("I can't get the fire started. The wind outside is really too strong.")
                    return

                epg.play_sound("fire_lit.wav")
                epg.play_sound("fire.mp3", -1)
                self.game.wind_sound.stop()

                self.game.progress["fireplace_lit"] = 1
                self.game.reduce_item("firewood")
                self.fire_sprite = epg.OsADynamic(
                    epg.Animation(epg.load_sheet("fire.png", x=6, y=1, load=epg.get_image), interval=130),
                    total=float("inf"), x=self.rect.x + 70, y=self.rect.y + 100
                )

                self.game.act(Delay(1000) >> FadeOut(500) >> self.game.end_game) # end the game currently
            case "radio":
                self.game.put(Radio, topleft=Radio.POS[1])

            case "vase":
                self.game.put(Vase, topleft=Vase.POS[1])

    def update(self):
        super().update()
        if self.fire_sprite:
            self.fire_sprite.update()

    def draw(self, screen):
        super().draw(screen)
        if self.fire_sprite:
            self.fire_sprite.draw(screen)

class Table(GameSprite):
    NAME = "table"

    def click(self):
        match self.game.selected_item:
            case None:
                if not all(self.game.progress["table_cleared"]):
                    self.game.talk("How should I deal with this table?",
                                   "Even if I want to do something to it, I have to empty it first.")
                else:
                    if self.state == None:
                        self.game.talk("This table is quite heavy,",
                                       "But with my strength, I should be able to flip it over.")
                        if self.game.perform(3):
                            self.switch_state("flipped")
                    elif self.state == "flipped":
                        self.game.talk("I need to use some tools to do something to it.")
            case "saw":
                if self.state == None:
                    self.game.talk("If I want to saw off the table legs, I must first turn it over.")
                elif self.state == "flipped":
                    self.game.talk("I can saw off the table legs,", "Then I'll have some firewood to use.")
                    if self.game.check_hands_full():
                        return
                    if self.game.perform(4):
                        epg.play_sound("saw.wav")
                        self.switch_state("broken")
                        self.orig_rect = self.image.get_rect(midbottom=self.rect.midbottom)
                        self.game.gain("firewood")

            case "radio":
                if self.state == None:
                    self.game.put(Radio, topleft=Radio.POS[0])

            case "vase":
                if self.state == None:
                    self.game.put(Vase, topleft=Vase.POS[0])

class Saw(Item):
    NAME = "saw"

class Radio(Item):
    NAME = "radio"
    POS = [(530, 300), (146, 134)]

    def click(self):
        super().click()
        self.game.progress["table_cleared"][1] = 1

    def put(self):
        if self.rect.topleft == self.POS[0]:
            self.game.progress["table_cleared"][1] = 0

class Vase(Item):
    NAME = "vase"
    POS = [(627, 262), (264, 90)]

    def click(self):
        super().click()
        self.game.progress["table_cleared"][0] = 1

    def put(self):
        if self.rect.topleft == self.POS[0]:
            self.game.progress["table_cleared"][0] = 0