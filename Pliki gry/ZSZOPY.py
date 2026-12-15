"""Główny plik uruchomieniowy gry ZSZOPY THE GAME."""

import os
import sys

# Zapewnia poprawne importy modułów zarówno z katalogu głównego, jak i z VS Code
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from game import run_game


if __name__ == "__main__":
    run_game()
