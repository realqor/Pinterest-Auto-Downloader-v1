#!/usr/bin/env python3

import hashlib
import os
import re
import sys
import urllib.request
import urllib.error

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("Le module 'playwright' n'est pas installé.")
    print("Lancez ces deux commandes puis relancez le script :")
    print("    pip install playwright")
    print("    python -m playwright install chromium")
    sys.exit(1)

NB_IMAGES = 50
BASE = os.path.dirname(os.path.abspath(__file__))
SESSION = os.path.join(BASE, "pinterest_session.json")
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

RE_PIN = re.compile(r"https://i\.pinimg\.com/(?:236x|474x|564x|736x|originals)/[^\s\"']+")

JS_COLLECT = r"""
() => {
  const LABEL = /^(sponsoris[ée]e?|sponsored|promu[es]?|promoted|publicit[ée]|annonce|anzeige|werbung|patrocinado|pubblicit[àa]|advertisement|ad)(\s+(par|by|von|por|da|de)\b.*)?$/i;

  const isAd = (card) => {
    const al = (card.getAttribute('aria-label') || '').trim();
    if (al.length < 60 && LABEL.test(al)) return true;
    if (card.querySelector('[data-test-id*="promoted" i], [data-test-id*="sponsor" i]')) return true;
    for (const el of card.querySelectorAll('*')) {
      if (el.children.length) continue;
      const t = (el.textContent || '').trim();
      if (t && t.length < 60 && LABEL.test(t)) return true;
    }
    return false;
  };

  const out = [];
  const seen = new Set();
  document.querySelectorAll('a[href*="/pin/"]').forEach(a => {
    const m = (a.getAttribute('href') || '').match(/\/pin\/(\d+)/);
    if (!m || seen.has(m[1])) return;
    const card = a.closest(
      '[data-test-id="pin"], [data-test-id="pinWrapper"], [data-grid-item], [role="listitem"]'
    ) || a;
    const img = a.querySelector('img') || card.querySelector('img');
    if (!img) return;
    seen.add(m[1]);
    if (isAd(card)) { out.push({id: m[1], ad: true}); return; }
    let url = img.src || '';
    const srcset = img.getAttribute('srcset');
    if (srcset) {
      const parts = srcset.split(',').map(s => s.trim().split(' ')[0]);
      url = parts[parts.length - 1] || url;
    }
    if (url) out.push({id: m[1], url: url});
  });
  return out;
}
"""



def ordinal(n: int) -> str:
    if 10 <= n % 100 <= 13:
        suffixe = "th"
    else:
        suffixe = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffixe}"


def prochain_dossier() -> str:
    existants = []
    for nom in os.listdir(BASE):
        m = re.fullmatch(r"(\d+)(st|nd|rd|th)", nom)
        if m and os.path.isdir(os.path.join(BASE, nom)):
            existants.append(int(m.group(1)))
    n = max(existants, default=0) + 1
    chemin = os.path.join(BASE, ordinal(n))
    os.makedirs(chemin)
    return chemin



def cle_image(url: str) -> str:
    sans_taille = re.sub(r"^https://i\.pinimg\.com/[^/]+/", "", url)
    return os.path.splitext(sans_taille.split("?")[0])[0]


def version_originale(url: str) -> str:
    return re.sub(r"^(https://i\.pinimg\.com/)[^/]+/", r"\1originals/", url)


def version_736(url: str) -> str:
    return re.sub(r"^(https://i\.pinimg\.com/)[^/]+/", r"\g<1>736x/", url)


def candidats(url: str) -> list[str]:
    orig = version_originale(url)
    base = os.path.splitext(orig.split("?")[0])[0]
    liste = [orig]
    for ext in (".jpg", ".png"):
        if base + ext not in liste:
            liste.append(base + ext)
    liste.append(version_736(url))
    liste.append(url)
    return liste


def telecharger(url: str) -> bytes | None:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            if not r.headers.get_content_type().startswith("image/"):
                return None
            data = r.read()
        return data if len(data) > 500 else None
    except (urllib.error.URLError, TimeoutError, OSError):
        return None


def extension(url: str) -> str:
    ext = os.path.splitext(url.split("?")[0])[1].lower()
    return ext if ext in (".jpg", ".jpeg", ".png", ".gif", ".webp") else ".jpg"


def fermer_popups(page):
    try:
        page.keyboard.press("Escape")
        page.evaluate(
            """() => {
              document.querySelectorAll('[role="dialog"]').forEach(e => e.remove());
              document.body.style.overflow = 'auto';
            }"""
        )
    except Exception:
        pass



def connexion():
    with sync_playwright() as p:
        navigateur = p.chromium.launch(headless=False)
        ctx = navigateur.new_context(user_agent=USER_AGENT, locale="fr-FR")
        page = ctx.new_page()
        page.goto("https://www.pinterest.com/login/")
        input("Connectez-vous à Pinterest dans la fenêtre, puis appuyez sur Entrée ici... ")
        ctx.storage_state(path=SESSION)
        navigateur.close()
    print(f"Session enregistrée dans '{SESSION}'. Ne partagez pas ce fichier.")



def recuperer_urls(lien: str, cible: int) -> list[str]:
    trouvees: dict[str, str] = {}   # clé image -> url
    id_vers_cle: dict[str, str] = {}
    pubs: set[str] = set()

    with sync_playwright() as p:
        try:
            navigateur = p.chromium.launch(headless=True)
        except Exception as e:
            print("Impossible de lancer le navigateur interne.")
            print("Lancez : python -m playwright install chromium")
            print(f"(détail : {str(e).splitlines()[0]})")
            sys.exit(1)

        options = dict(
            user_agent=USER_AGENT,
            locale="fr-FR",
            viewport={"width": 1400, "height": 1000},
        )
        if os.path.exists(SESSION):
            options["storage_state"] = SESSION
            print("Session Pinterest chargée.")
        ctx = navigateur.new_context(**options)
        page = ctx.new_page()
        print("Ouverture de la page Pinterest...")
        try:
            page.goto(lien, wait_until="domcontentloaded", timeout=60000)
        except Exception as e:
            print(f"Impossible d'ouvrir le lien : {str(e).splitlines()[0]}")
            navigateur.close()
            sys.exit(1)
        page.wait_for_timeout(3500)

        sans_nouveau = 0
        for _ in range(600):
            fermer_popups(page)
            avant = len(trouvees)

            for it in page.evaluate(JS_COLLECT):
                pid = it["id"]
                if it.get("ad"):
                    pubs.add(pid)
                    cle = id_vers_cle.pop(pid, None)
                    if cle:
                        trouvees.pop(cle, None)
                    continue
                if pid in pubs or not RE_PIN.match(it["url"]):
                    continue
                cle = cle_image(it["url"])
                if cle in trouvees:
                    continue
                trouvees[cle] = it["url"]
                id_vers_cle[pid] = cle

            print(f"  {min(len(trouvees), cible)}/{cible} images repérées", end="\r")
            if len(trouvees) >= cible:
                break

            sans_nouveau = sans_nouveau + 1 if len(trouvees) == avant else 0
            if sans_nouveau >= 20:
                break

            if sans_nouveau and sans_nouveau % 5 == 0:
                page.mouse.wheel(0, -1500)
                page.wait_for_timeout(1200)
                page.mouse.wheel(0, 3000)
                page.wait_for_timeout(2500)
            else:
                page.mouse.wheel(0, 700)
                page.wait_for_timeout(900)

        navigateur.close()

    print()
    if pubs:
        print(f"{len(pubs)} publicité(s) ignorée(s).")
    return list(trouvees.values())[:cible]


def main():
    if "--login" in sys.argv:
        connexion()
        return

    lien = input("Lien Pinterest : ").strip()
    if "pinterest" not in lien and "pin.it" not in lien:
        print("Ce lien ne semble pas être un lien Pinterest.")
        sys.exit(1)

    saisie = input(f"Nombre d'images à télécharger [{NB_IMAGES}] : ").strip()
    if saisie == "":
        nb = NB_IMAGES
    elif saisie.isdigit() and int(saisie) > 0:
        nb = int(saisie)
    else:
        print("Nombre invalide, il faut un entier positif.")
        sys.exit(1)

    cible = nb + max(10, nb // 2)
    urls = recuperer_urls(lien, cible)
    if not urls:
        print("Aucune image trouvée (page privée, lien invalide ou connexion exigée).")
        sys.exit(1)
    if len(urls) < nb:
        print(f"Seulement {len(urls)} images trouvées sur cette page (au lieu de {nb}).")
        if not os.path.exists(SESSION):
            print("Astuce : Pinterest limite les visiteurs non connectés.")
            print("Lancez une fois 'python Pinterest-Downloader.py --login' puis réessayez.")

    dossier = prochain_dossier()
    ok = 0
    hashes: set[str] = set()
    doublons = 0
    for url in urls:
        if ok >= nb:
            break
        data, source = None, None
        for candidat in candidats(url):
            data = telecharger(candidat)
            if data:
                source = candidat
                break
        if not data:
            print("  échec (image ignorée)")
            continue
        h = hashlib.sha1(data).hexdigest()
        if h in hashes:
            doublons += 1
            continue
        hashes.add(h)
        ok += 1
        nom = f"{ok}{extension(source)}"
        with open(os.path.join(dossier, nom), "wb") as f:
            f.write(data)
        print(f"[{ok}/{nb}] {nom}")

    if doublons:
        print(f"{doublons} doublon(s) ignoré(s).")
    print(f"\nTerminé : {ok} image(s) dans '{dossier}'.")


if __name__ == "__main__":
    main()