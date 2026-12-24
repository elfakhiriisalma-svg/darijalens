"""Capture automatique des ecrans de DarijaLens dans docs/images.

Prerequis : API (port 8000) et web (port 5173) deja lances.
Les identifiants administrateur sont lus dans .env (jamais affiches).
"""
import os
import re
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "images"
OUT.mkdir(parents=True, exist_ok=True)
URL = "http://localhost:5173/"


def read_env():
    values = {}
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        m = re.match(r"\s*([A-Z_]+)\s*=\s*(.*)\s*$", line)
        if m:
            values[m.group(1)] = m.group(2).strip().strip('"').strip("'")
    return values


env = read_env()
email, password = env["ADMIN_EMAIL"], env["ADMIN_PASSWORD"]


import sys
ONLY = set(sys.argv[1:])


def step(name, fn):
    if ONLY and name not in ONLY and name != "connexion":
        return
    try:
        fn()
        print("ok  ", name)
    except Exception as exc:  # une capture ratee ne bloque pas les autres
        print("RATE", name, "->", str(exc).splitlines()[0])


with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1366, "height": 850})

    def shot(name, full=True):
        page.wait_for_timeout(800)
        page.screenshot(path=str(OUT / f"{name}.png"), full_page=full)

    def goto(hash_):
        page.goto(URL + hash_)
        page.wait_for_load_state("networkidle")

    def inscription():
        page.goto(URL)
        page.get_by_role("button", name="Créer un compte").first.click()
        shot("inscription")

    def login():
        page.goto(URL)
        page.wait_for_load_state("networkidle")
        page.get_by_label("Adresse e-mail").fill(email)
        page.get_by_label("Mot de passe").fill(password)
        page.get_by_role("button", name="Se connecter").last.click()
        page.get_by_text("Administration").first.wait_for(timeout=20000)

    def analyse(text, name):
        goto("#/")
        page.locator("#text").fill(text)
        page.get_by_role("button", name="Analyser").first.click()
        page.get_by_text("Ce que le modèle a lu").wait_for(timeout=90000)
        shot(name)

    step("inscription", inscription)
    step("connexion", login)
    step("analyse", lambda: analyse("hadchi zwin bzaf", "analyse"))
    step(
        "analyse-mixte",
        lambda: analyse(
            "daba hadchi zwin bzaf, walakin ma3ndich flus kamlin, nqdr nakhd chi reduction",
            "analyse-mixte",
        ),
    )

    def traduction():
        goto("#/")
        page.locator("#text").fill("hadchi zwin bzaf, bghit nchrih")
        page.get_by_role("button", name="Traduire").first.click()
        page.get_by_text("Traduction en cours").wait_for(state="detached", timeout=120000)
        shot("traduction")

    step("traduction", traduction)
    step("historique", lambda: (goto("#/history"), shot("historique")))
    step("dashboard", lambda: (goto("#/dashboard"), shot("dashboard")))
    step("profil", lambda: (goto("#/profile"), shot("profil")))
    step("aide", lambda: (goto("#/help"), shot("aide")))
    step("admin", lambda: (goto("#/admin"), shot("admin")))

    def admin_confirm():
        goto("#/admin")
        page.get_by_role("button", name="Bloquer", exact=True).first.click()
        shot("admin-confirmation", full=False)

    step("admin-confirmation", admin_confirm)
    browser.close()
print("Termine. Images dans docs\\images")
