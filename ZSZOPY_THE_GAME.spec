# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for ZSZOPY THE GAME (single-file standalone build)."""

import os

ROOT = os.path.abspath(SPECPATH)

datas = [
    (os.path.join(ROOT, "Tekstury", "Bartek"), os.path.join("Tekstury", "Bartek")),
    (os.path.join(ROOT, "Tekstury", "Tomek"), os.path.join("Tekstury", "Tomek")),
    (os.path.join(ROOT, "Tekstury", "Karol"), os.path.join("Tekstury", "Karol")),
    (os.path.join(ROOT, "Tekstury", "Mati"), os.path.join("Tekstury", "Mati")),
    (os.path.join(ROOT, "Tekstury", "Wiciu"), os.path.join("Tekstury", "Wiciu")),
    (os.path.join(ROOT, "Tekstury", "Enemy"), os.path.join("Tekstury", "Enemy")),
    (os.path.join(ROOT, "Tekstury", "EnemyMewa"), os.path.join("Tekstury", "EnemyMewa")),
    (os.path.join(ROOT, "Tekstury", "EnemyMenel"), os.path.join("Tekstury", "EnemyMenel")),
    (os.path.join(ROOT, "Tekstury", "EnemyPunkRunner"), os.path.join("Tekstury", "EnemyPunkRunner")),
    (os.path.join(ROOT, "Tekstury", "EnemyPunkBrawler"), os.path.join("Tekstury", "EnemyPunkBrawler")),
    (os.path.join(ROOT, "Tekstury", "EnemyPunkMolotov"), os.path.join("Tekstury", "EnemyPunkMolotov")),
    (os.path.join(ROOT, "Tekstury", "Boss"), os.path.join("Tekstury", "Boss")),
    (os.path.join(ROOT, "Tekstury", "BossMasuj"), os.path.join("Tekstury", "BossMasuj")),
    (os.path.join(ROOT, "Tekstury", "BossKamil"), os.path.join("Tekstury", "BossKamil")),
    (os.path.join(ROOT, "Tekstury", "Tiles"), os.path.join("Tekstury", "Tiles")),
    (os.path.join(ROOT, "Tekstury", "Points", "Money_clean.png"), os.path.join("Tekstury", "Points")),
    (os.path.join(ROOT, "Tekstury", "Points", "Health_clean.png"), os.path.join("Tekstury", "Points")),
    (os.path.join(ROOT, "Tekstury", "Background", "Szopa_Background_blurred.png"), os.path.join("Tekstury", "Background")),
    (os.path.join(ROOT, "Tekstury", "Background", "Plaza_Background_blurred.png"), os.path.join("Tekstury", "Background")),
    (os.path.join(ROOT, "Tekstury", "Background", "Klub_Background_blurred.png"), os.path.join("Tekstury", "Background")),
    (os.path.join(ROOT, "Dzwieki"), "Dzwieki"),
]

a = Analysis(
    [os.path.join(ROOT, "Pliki gry", "ZSZOPY.py")],
    pathex=[os.path.join(ROOT, "Pliki gry")],
    binaries=[],
    datas=datas,
    hiddenimports=["boss_kamil", "enemy_club"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["PIL", "Pillow", "generate_assets", "generate_chapter2_assets", "generate_chapter3_assets", "tkinter"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="ZSZOPY_THE_GAME",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
