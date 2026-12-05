# main.py — ROAD RUSH v2
# Android/desktop arcade racing prototype built with Kivy.
# Desktop: pip install kivy && python main.py
# Android APK: build with Buildozer on Linux.

import math
import random
import os
import wave
import struct
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.core.audio import SoundLoader
from kivy.graphics import Color, Rectangle, Line, Triangle, Ellipse, RoundedRectangle
from kivy.uix.widget import Widget
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout


CARS = [
    {"name": "SPORT RED", "color": (0.82, 0.07, 0.045), "power": 1.00, "handling": 1.00},
    {"name": "BLUE GT", "color": (0.05, 0.22, 0.82), "power": 1.08, "handling": 0.94},
    {"name": "RALLY YELLOW", "color": (0.95, 0.72, 0.04), "power": 0.96, "handling": 1.12},
]
TRACKS = [
    {"name": "GREEN VALLEY", "length": 5000, "bend": 0.85, "weather": "CLEAR"},
    {"name": "COAST ROAD", "length": 6500, "bend": 1.25, "weather": "CLOUDY"},
    {"name": "MOUNTAIN PASS", "length": 7000, "bend": 1.65, "weather": "RAIN"},
]


class RoadRush(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.state = "menu"
        self.car_index = 0
        self.track_index = 0
        self.weather = "CLEAR"
        self.speed = 0.0
        self.rpm = 900
        self.gear = 1
        self.max_gear = 6
        self.steering = 0
        self.braking = False
        self.throttle = False
        self.distance = 0.0
        self.player_offset = 0.0
        self.road_phase = 0.0
        self.curve = 0.0
        self.curve_target = 0.0
        self.opponents = []
        self.position = 1
        self.elapsed = 0.0
        self.race_time = 0.0
        self.touch_steering = {}
        self.sound = None
        self.sound_enabled = True
        self.quality = "HIGH"
        self.rain_drops = []
        self._create_ui()
        self._make_opponents()
        self.bind(size=self.layout_ui, pos=self.layout_ui)
        Clock.schedule_interval(self.update, 1 / 60)

    @property
    def car(self):
        return CARS[self.car_index]

    @property
    def track(self):
        return TRACKS[self.track_index]

    def _create_ui(self):
        self.hud = Label(text="", markup=True, font_size="16sp",
                         halign="left", valign="top", size_hint=(None, None))
        self.add_widget(self.hud)

        self.title = Label(text="[b]ROAD RUSH[/b]\\n[ size=16 ]ARCADE RACING[/size]",
                           markup=True, font_size="34sp",
                           halign="center", valign="middle")
        self.add_widget(self.title)

        self.menu = BoxLayout(orientation="vertical", spacing=8,
                              size_hint=(None, None), size=(220, 290))
        self.start_btn = Button(text="START RACE", font_size="18sp")
        self.car_btn = Button(text="CAR: SPORT RED")
        self.track_btn = Button(text="TRACK: GREEN VALLEY")
        self.settings_btn = Button(text="SETTINGS")
        self.menu.add_widget(self.start_btn)
        self.menu.add_widget(self.car_btn)
        self.menu.add_widget(self.track_btn)
        self.menu.add_widget(self.settings_btn)
        self.add_widget(self.menu)
        self.start_btn.bind(on_release=self.start_race)
        self.car_btn.bind(on_release=self.next_car)
        self.track_btn.bind(on_release=self.next_track)
        self.settings_btn.bind(on_release=self.toggle_settings)

        self.brake_btn = Button(text="BRAKE", size_hint=(None, None),
                                size=(112, 62), background_color=(0.72, 0.12, 0.08, 1))
        self.gas_btn = Button(text="GAS", size_hint=(None, None),
                              size=(112, 62), background_color=(0.08, 0.52, 0.18, 1))
        self.up_btn = Button(text="GEAR +", size_hint=(None, None), size=(88, 46))
        self.down_btn = Button(text="GEAR -", size_hint=(None, None), size=(88, 46))
        self.pause_btn = Button(text="PAUSE", size_hint=(None, None), size=(82, 42))
        for b in (self.brake_btn, self.gas_btn, self.up_btn, self.down_btn, self.pause_btn):
            self.add_widget(b)
        self.brake_btn.bind(on_press=lambda *_: self.set_brake(True),
                            on_release=lambda *_: self.set_brake(False))
        self.gas_btn.bind(on_press=lambda *_: self.set_gas(True),
                          on_release=lambda *_: self.set_gas(False))
        self.up_btn.bind(on_release=lambda *_: self.change_gear(1))
        self.down_btn.bind(on_release=lambda *_: self.change_gear(-1))
        self.pause_btn.bind(on_release=self.pause_race)

        self.status = Label(text="", markup=True, font_size="22sp",
                            halign="center", valign="middle")
        self.add_widget(self.status)

    def layout_ui(self, *_):
        w, h = self.size
        self.hud.pos = (12, h - 112)
        self.hud.size = (w * .68, 105)
        self.hud.text_size = self.hud.size
        self.title.center = (w / 2, h * .72)
        self.title.size = (w * .9, h * .25)
        self.menu.center = (w / 2, h * .43)
        self.brake_btn.pos = (w - 126, 16)
        self.gas_btn.pos = (w - 246, 16)
        self.up_btn.pos = (w - 104, 92)
        self.down_btn.pos = (w - 104, 42)
        self.pause_btn.pos = (12, 16)
        self.status.center = (w / 2, h * .57)
        self.status.size = (w * .9, h * .2)

    def next_car(self, *_):
        self.car_index = (self.car_index + 1) % len(CARS)
        self.car_btn.text = "CAR: " + self.car["name"]

    def next_track(self, *_):
        self.track_index = (self.track_index + 1) % len(TRACKS)
        self.track_btn.text = "TRACK: " + self.track["name"]

    def toggle_settings(self, *_):
        self.quality = "LOW" if self.quality == "HIGH" else "HIGH"
        self.settings_btn.text = "GRAPHICS: " + self.quality

    def _make_opponents(self):
        self.opponents = []
        for i in range(8):
            self.opponents.append({
                "z": random.uniform(.05, 1.15),
                "lane": random.choice([-.62, 0, .62]),
                "speed": random.uniform(105, 190),
                "color": random.choice([
                    (.78, .08, .05), (.04, .20, .78), (.92, .76, .05),
                    (.12, .52, .22), (.55, .56, .60), (.18, .18, .20)
                ]),
                "passed": False
            })

    def start_race(self, *_):
        self.state = "race"
        self.distance = 0
        self.speed = 0
        self.rpm = 900
        self.gear = 1
        self.player_offset = 0
        self.elapsed = 0
        self._make_opponents()
        self.title.text = ""
        self.menu.opacity = 0
        self.menu.disabled = True
        self.status.text = ""
        self._start_engine_sound()

    def _start_engine_sound(self):
        # Optional engine loop. The game still works if audio is unsupported.
        try:
            if self.sound is None:
                self.sound = SoundLoader.load("engine.wav")
            if self.sound and self.sound_enabled:
                self.sound.loop = True
                self.sound.volume = 0.18
                if not self.sound.state == "play":
                    self.sound.play()
        except Exception:
            self.sound = None

    def _stop_engine_sound(self):
        try:
            if self.sound:
                self.sound.stop()
        except Exception:
            pass

    def pause_race(self, *_):
        if self.state == "race":
            self.state = "paused"
            self.status.text = "[b]PAUSED[/b]\\nPress PAUSE to continue"
            self._stop_engine_sound()
        elif self.state == "paused":
            self.state = "race"
            self.status.text = ""
            self._start_engine_sound()

    def end_race(self, message):
        self.state = "result"
        self._stop_engine_sound()
        self.status.text = f"[b]{message}[/b]\\nDistance: {self.distance/1000:.2f} km\\nTime: {self.race_time:.1f} s"
        self.menu.opacity = 1
        self.menu.disabled = False
        self.start_btn.text = "RACE AGAIN"

    def change_gear(self, direction):
        if self.state != "race":
            return
        new_gear = max(1, min(self.max_gear, self.gear + direction))
        if new_gear != self.gear:
            self.gear = new_gear
            self.rpm = max(900, self.rpm * (0.72 if direction > 0 else 1.25))

    def set_brake(self, value):
        self.braking = value

    def set_gas(self, value):
        self.throttle = value

    def on_touch_down(self, touch):
        if super().on_touch_down(touch):
            return True
        if self.state != "race":
            return False
        if touch.y < self.height * .43 and touch.x < self.width * .58:
            self.touch_steering[touch.uid] = -1 if touch.x < self.width * .29 else 1
            self._refresh_steering()
            return True
        return False

    def on_touch_up(self, touch):
        if touch.uid in self.touch_steering:
            del self.touch_steering[touch.uid]
            self._refresh_steering()
            return True
        return super().on_touch_up(touch)

    def _refresh_steering(self):
        self.steering = max(-1, min(1, sum(self.touch_steering.values())))

    def on_key_down(self, window, key, scancode, codepoint, modifiers):
        if key in (276, 97): self.steering = -1
        if key in (275, 100): self.steering = 1
        if key in (274, 115): self.braking = True
        if key in (273, 119): self.throttle = True
        if key in (32,): self.pause_race()
        if key in (61, 270): self.change_gear(1)
        if key in (45, 269): self.change_gear(-1)
        return True

    def on_key_up(self, window, key, *args):
        if key in (276, 97, 275, 100): self.steering = 0
        if key in (274, 115): self.braking = False
        if key in (273, 119): self.throttle = False
        return True

    def road_center(self, y, horizon, bottom, width):
        depth = max(0, min(1, (y - horizon) / max(1, bottom - horizon)))
        bend = self.curve * depth * depth * width * .25 * self.track["bend"]
        return width / 2 + bend - self.player_offset * width * .16 * depth

    def update(self, dt):
        dt = min(dt, .04)
        if self.state == "race":
            self.elapsed += dt
            self.race_time += dt
            limits = [0, 48, 78, 112, 148, 185, 225]
            car_power = self.car["power"]
            if self.braking:
                self.speed = max(0, self.speed - 185 * dt)
            elif self.throttle:
                self.speed += (52 * car_power / (0.75 + self.gear * .15)) * dt
            else:
                self.speed = max(0, self.speed - 12 * dt)
            self.speed = min(self.speed, limits[self.gear])
            target_rpm = 900 + (self.speed / max(1, limits[self.gear])) * 6100
            self.rpm += (target_rpm - self.rpm) * min(1, dt * 5)
            self.rpm = max(800, min(7500, self.rpm))
            self.distance += self.speed / 3.6 * dt

            if random.random() < .008:
                self.curve_target = random.uniform(-1, 1)
            self.curve += (self.curve_target - self.curve) * dt * .42
            self.road_phase += self.speed * dt * .014
            self.player_offset += self.steering * dt * (1.05 + self.speed / 130) * self.car["handling"]
            self.player_offset -= self.curve * dt * self.speed / 420
            self.player_offset = max(-1.35, min(1.35, self.player_offset))

            for car in self.opponents:
                car["z"] += (self.speed - car["speed"]) * dt / 850
                if car["z"] > 1.18:
                    car["z"] = random.uniform(-.25, -.05)
                    car["lane"] = random.choice([-.62, 0, .62])
                    car["speed"] = random.uniform(100, 195)
                    car["passed"] = False
                if car["z"] < -.35:
                    car["z"] = random.uniform(.95, 1.18)
                if .78 < car["z"] < .94 and abs(car["lane"] - self.player_offset * .6) < .24:
                    self.speed = max(0, self.speed - 95 * dt)
                if car["z"] > 1 and not car["passed"]:
                    car["passed"] = True

            self.position = 1 + sum(1 for c in self.opponents if c["z"] < .45)
            if abs(self.player_offset) > 1.18:
                self.speed = max(0, self.speed - 45 * dt)
            if self.distance >= self.track["length"]:
                self.end_race("FINISH!")
        self.draw_scene()

    def draw_car(self, cx, y, cw, ch, color, player=False):
        with self.canvas:
            # Tires
            Color(.018, .018, .02, 1)
            Rectangle(pos=(cx-cw*.53, y+ch*.13), size=(cw*.16, ch*.48))
            Rectangle(pos=(cx+cw*.37, y+ch*.13), size=(cw*.16, ch*.48))
            # Body and rear fenders
            Color(*color)
            Triangle(points=[cx-cw*.42,y+ch*.12, cx-cw*.34,y+ch*.76,
                             cx-cw*.22,y+ch, cx+cw*.22,y+ch,
                             cx+cw*.34,y+ch*.76, cx+cw*.42,y+ch*.12])
            Rectangle(pos=(cx-cw*.42, y+ch*.12), size=(cw*.84, ch*.42))
            # Rear glass
            Color(.035, .09, .13, 1)
            Triangle(points=[cx-cw*.28,y+ch*.63, cx-cw*.18,y+ch*.88,
                             cx+cw*.18,y+ch*.88, cx+cw*.28,y+ch*.63])
            # Spoiler
            Color(.08, .08, .09, 1)
            Rectangle(pos=(cx-cw*.34, y+ch*.83), size=(cw*.68, max(2, ch*.035)))
            # Lights
            Color(1, .035, .015, 1)
            Rectangle(pos=(cx-cw*.34, y+ch*.20), size=(cw*.17, ch*.075))
            Rectangle(pos=(cx+cw*.17, y+ch*.20), size=(cw*.17, ch*.075))
            # bumper and plate
            Color(.72, .74, .76, 1)
            Rectangle(pos=(cx-cw*.18, y+ch*.12), size=(cw*.36, ch*.045))
            Color(.04, .04, .045, 1)
            Rectangle(pos=(cx-cw*.10, y+ch*.27), size=(cw*.20, ch*.055))

    def draw_scene(self):
        self.canvas.clear()
        w, h = self.size
        horizon, bottom = h*.47, h*.055
        wet = self.track["weather"] == "RAIN"
        with self.canvas:
            # sky and landscape
            sky = (.42, .65, .78, 1) if self.track["weather"] != "CLOUDY" else (.35, .39, .43, 1)
            Color(*sky)
            Rectangle(pos=(0, horizon), size=(w, h-horizon))
            Color(.14, .30, .17, 1)
            Rectangle(pos=(0, horizon-10), size=(w, 28))
            Color(.12, .30, .12, 1)
            Rectangle(pos=(0, 0), size=(w, horizon))
            # Road perspective
            tc = self.road_center(horizon, horizon, bottom, w)
            bc = self.road_center(bottom, horizon, bottom, w)
            th, bh = w*.115, w*.47
            Color(.17, .18, .19, 1) if wet else Color(.23, .23, .24, 1)
            Triangle(points=[tc-th,horizon, tc+th,horizon, bc+bh,bottom, bc-bh,bottom])
            # road edge
            Color(.92, .91, .82, 1)
            for side in (-1, 1):
                Line(points=[tc+side*th,horizon, bc+side*bh,bottom], width=2)
            # kerbs and dashed centre line
            for i in range(18):
                t = (i + self.road_phase % 1) / 18
                y = horizon + (bottom-horizon)*t
                half = th + (bh-th)*t
                center = self.road_center(y, horizon, bottom, w)
                band = max(2, h*.006*(.25+t))
                Color(.9,.9,.88,1) if i % 2 else Color(.78,.06,.04,1)
                Rectangle(pos=(center-half-6*t,y), size=(6*t+1,band))
                Rectangle(pos=(center+half,y), size=(6*t+1,band))
            for i in range(13):
                t = (i + (self.road_phase*1.6 % 1)) / 13
                y = horizon + (bottom-horizon)*t
                center = self.road_center(y, horizon, bottom, w)
                Color(.95,.92,.72,1)
                Rectangle(pos=(center-(2+5*t)/2,y), size=(2+5*t,3+20*t))
            # opponent cars
            for c in sorted(self.opponents, key=lambda a:a["z"]):
                z = max(0,min(1,c["z"]))
                y = horizon + (bottom-horizon)*z
                center = self.road_center(y,horizon,bottom,w)
                half = th+(bh-th)*z
                self.draw_car(center+c["lane"]*half*.78,y,14+50*z,24+78*z,c["color"])
            # player vehicle
            self.draw_car(w*.5,h*.025,w*.22,h*.25,self.car["color"],True)
            # Rain streaks
            if wet:
                Color(.78,.86,.92,.32)
                for i in range(35):
                    x = (i*83 + int(self.elapsed*190)) % max(1,int(w))
                    y = (i*137 + int(self.elapsed*310)) % max(1,int(h))
                    Line(points=[x,y,x-5,y-15],width=1)

            # Dashboard overlay / speed and RPM arcs
            Color(.025,.025,.03,.82)
            RoundedRectangle(pos=(w*.03,h*.015), size=(w*.42,h*.09), radius=[12])
            Color(.9,.92,.95,1)
            Line(circle=(w*.16,h*.06,h*.035,205,335), width=2)
            Color(.95,.25,.08,1)
            angle = 205 + (self.rpm/7500)*130
            Line(points=[w*.16,h*.06,
                         w*.16+math.cos(math.radians(angle))*w*.03,
                         h*.06+math.sin(math.radians(angle))*w*.03],width=2.5)

        self.hud.text = (f"[b]{int(self.speed):03d} km/h[/b]     Gear: [b]{self.gear}[/b]\\n"
                         f"RPM: {int(self.rpm)}     Position: [b]{self.position}/9[/b]\\n"
                         f"Distance: {self.distance/1000:.2f}/{self.track['length']/1000:.1f} km")
        self.hud.opacity = 1 if self.state in ("race","paused","result") else 0
        self.title.opacity = 1 if self.state == "menu" else 0
        self.menu.opacity = 1 if self.state in ("menu","result") else 0
        self.menu.disabled = self.state not in ("menu","result")
        controls_opacity = 1 if self.state == "race" else 0
        for b in (self.brake_btn,self.gas_btn,self.up_btn,self.down_btn,self.pause_btn):
            b.opacity = controls_opacity
            b.disabled = not bool(controls_opacity)
        if self.state == "menu":
            self.status.text = f"Choose a car and track\\n{self.track['weather']} • {self.track['length']/1000:.1f} km"
        elif self.state == "race":
            self.status.text = ""
        elif self.state == "paused":
            pass

class RoadRushApp(App):
    def build(self):
        Window.clearcolor = (.04,.05,.06,1)
        game = RoadRush()
        Window.bind(on_key_down=game.on_key_down, on_key_up=game.on_key_up)
        return game

if __name__ == "__main__":
    RoadRushApp().run()
