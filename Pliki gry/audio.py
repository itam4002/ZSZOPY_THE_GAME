"""Retro sound effects and chiptune music manager."""

import os
import pygame

from config import AUDIO_DIR


class SoundManager:
    """Loads generated WAV SFX/BGM and handles volume & mute toggling safely."""

    BASE_SFX_VOL = 0.65
    BASE_BGM_VOL = 0.40

    SFX_NAMES = (
        "jump",
        "attack_n",
        "attack_m",
        "hit",
        "cane",
        "insult",
        "coin",
        "heal",
        "boss_roar",
        "victory",
        "gameover",
        "buddha",
        "viking",
        "hippie",
        "batman",
        "explosion",
        "mewa",
        "fire",
        "guitar_thunder",
        "bandana_whip",
    )

    def __init__(self):
        self.enabled = False
        self.muted = False
        self.volume = 0.70
        self.sounds = {}
        self.bgm_loaded = False
        self._init_mixer()

    @property
    def volume_percent(self):
        return int(round(self.volume * 100))

    def _apply_volumes(self):
        if not self.enabled:
            return
        sfx_v = 0.0 if self.muted else self.BASE_SFX_VOL * self.volume
        bgm_v = 0.0 if self.muted else self.BASE_BGM_VOL * self.volume
        for snd in self.sounds.values():
            try:
                snd.set_volume(sfx_v)
            except pygame.error:
                pass
        if self.bgm_loaded:
            try:
                pygame.mixer.music.set_volume(bgm_v)
            except pygame.error:
                pass

    def _init_mixer(self):
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            self.enabled = True
        except pygame.error:
            self.enabled = False
            return

        for name in self.SFX_NAMES:
            path = os.path.join(AUDIO_DIR, f"{name}.wav")
            if os.path.exists(path):
                try:
                    snd = pygame.mixer.Sound(path)
                    snd.set_volume(self.BASE_SFX_VOL * self.volume)
                    self.sounds[name] = snd
                except pygame.error:
                    pass

        bgm_path = os.path.join(AUDIO_DIR, "bgm_retro.wav")
        if os.path.exists(bgm_path):
            try:
                pygame.mixer.music.load(bgm_path)
                pygame.mixer.music.set_volume(self.BASE_BGM_VOL * self.volume)
                self.bgm_loaded = True
            except pygame.error:
                self.bgm_loaded = False

    def set_volume(self, value):
        self.volume = round(max(0.0, min(1.0, float(value))), 2)
        if self.volume > 0.0 and self.muted:
            self.muted = False
            self._apply_volumes()
            self.start_music()
            return self.volume
        self._apply_volumes()
        return self.volume

    def change_volume(self, delta):
        return self.set_volume(self.volume + delta)

    def play(self, name):
        if not self.enabled or self.muted or self.volume <= 0.0:
            return
        snd = self.sounds.get(name)
        if snd:
            snd.play()

    def start_music(self):
        if not self.enabled or self.muted or not self.bgm_loaded:
            return
        try:
            self._apply_volumes()
            if not pygame.mixer.music.get_busy():
                pygame.mixer.music.play(-1)
        except pygame.error:
            pass

    def stop_music(self):
        if not self.enabled:
            return
        try:
            pygame.mixer.music.stop()
        except pygame.error:
            pass

    def toggle_mute(self):
        self.muted = not self.muted
        self._apply_volumes()
        if not self.enabled:
            return
        if self.muted:
            self.stop_music()
        else:
            self.start_music()
