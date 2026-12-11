"""
Chargement centralisé des ressources (images, sons, polices).

Chaque ressource n'est lue sur le disque qu'une seule fois puis gardée en cache.

ATTENTION : les surfaces renvoyées par `image()` sont partagées.
Ne jamais les modifier en place (fill, blit, set_alpha...) : utiliser
`image_copy()` pour obtenir une surface modifiable.
"""

import json
from functools import lru_cache
from pathlib import Path

import pygame

from src.settings import resources

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ASSETS_DIR = PROJECT_ROOT / "assets"
IMG_DIR = ASSETS_DIR / "img"
DLSS_IMG_DIR = ASSETS_DIR / resources.DLSS_IMAGES_DIR  # option "HOMEMADE DLSS UPSCALE" (fenêtre Options)
SOUNDS_DIR = ASSETS_DIR / "sounds"
FONTS_DIR = ASSETS_DIR / "fonts"
THEME_PATH = ASSETS_DIR.joinpath(*resources.GUI_THEME)
SCORES_FILE_PATH = PROJECT_ROOT / resources.SCORES_FILE
OPTIONS_FILE_PATH = PROJECT_ROOT / resources.OPTIONS_FILE

_dlss = False
_graphics_caches: list = []  # caches d'images, vidés quand on change de jeu d'images (cf. set_dlss)

_sound_volume = 1.0
_loaded_sounds: list = []  # pour leur appliquer un changement de volume


def graphics_cache(function):
    """lru_cache pour tout ce qui est calculé à partir des images : vidé par set_dlss()."""
    cached = lru_cache(maxsize=None)(function)
    _graphics_caches.append(cached)
    return cached


def set_dlss(enabled: bool) -> None:
    """Images de assets/img-dlss à la place de assets/img (les caches d'images sont vidés)."""
    global _dlss
    if enabled != _dlss:
        _dlss = enabled
        for cached in _graphics_caches:
            cached.cache_clear()


def dlss_enabled() -> bool:
    return _dlss


@graphics_cache
def image(*parts: str) -> pygame.Surface:
    """
    Image partagée (lecture seule) : assets/img/<parts...>, ou assets/img-dlss/<parts...> avec l'option DLSS.
    Une image DLSS absente est remplacée par l'originale ; une image DLSS d'une autre taille est remise à la
    taille de l'originale (les hitbox dépendent de la taille des images).
    """
    original = pygame.image.load(str(IMG_DIR.joinpath(*parts))).convert_alpha()
    dlss_path = DLSS_IMG_DIR.joinpath(*parts)
    if not _dlss or not dlss_path.exists():
        return original
    upscaled = pygame.image.load(str(dlss_path)).convert_alpha()
    if upscaled.get_size() != original.get_size():
        upscaled = pygame.transform.smoothscale(upscaled, original.get_size())
    return upscaled


def gui_theme():
    """Thème pygame_gui : le fichier, ou avec l'option DLSS une copie dont les images pointent vers img-dlss."""
    if not _dlss:
        return str(THEME_PATH)
    with open(THEME_PATH, encoding="utf-8") as f:
        text = f.read()
    image_dir, dlss_dir = f"assets/{IMG_DIR.name}/", f"assets/{DLSS_IMG_DIR.name}/"
    return json.loads(text.replace(image_dir, dlss_dir))


@graphics_cache
def image_flipped(*parts: str) -> pygame.Surface:
    """Image partagée retournée horizontalement (lecture seule)."""
    return pygame.transform.flip(image(*parts), True, False)


@graphics_cache
def image_with_alpha(alpha: int, *parts: str) -> pygame.Surface:
    """Copie partagée d'une image avec une transparence globale (lecture seule)."""
    surface = image(*parts).copy()
    surface.set_alpha(alpha)
    return surface


@graphics_cache
def image_scaled(size: tuple, *parts: str) -> pygame.Surface:
    """Image partagée redimensionnée (lecture seule)."""
    return pygame.transform.scale(image(*parts), size)


def image_copy(*parts: str) -> pygame.Surface:
    """Copie modifiable d'une image."""
    return image(*parts).copy()


@lru_cache(maxsize=None)
def sound(name: str) -> pygame.mixer.Sound:
    loaded = pygame.mixer.Sound(str(SOUNDS_DIR / name))
    loaded.set_volume(_sound_volume)
    _loaded_sounds.append(loaded)
    return loaded


def set_sound_volume(volume: float) -> None:
    """Volume (0-1) de tous les effets sonores, déjà chargés ou non."""
    global _sound_volume
    _sound_volume = volume
    for loaded in _loaded_sounds:
        loaded.set_volume(volume)


@lru_cache(maxsize=None)
def font(name: str, size: int) -> pygame.font.Font:
    return pygame.font.Font(str(FONTS_DIR / name), size)


def play_music(name: str) -> None:
    pygame.mixer.music.load(str(SOUNDS_DIR / name))
    pygame.mixer.music.play(-1)
