#!/usr/bin/env python3
"""Gestionnaire de session Pinterest compatible avec Pinterest-Downloader.py."""

import json
import os
import sys
import tempfile
import webbrowser
import shutil
import platform
from datetime import datetime
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("ERREUR : Playwright n'est pas installé.")
    print("Installez-le avec : python -m pip install playwright")
    input("Appuyez sur Entrée pour quitter...")
    raise SystemExit(1)


def dossier_application() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


BASE = dossier_application()
FICHIER_SESSION = BASE / "pinterest_session.json"
URL_CONNEXION = "https://www.pinterest.com/login/"
URL_ACCUEIL = "https://www.pinterest.com/"


def pause() -> None:
    input("\nAppuyez sur Entrée pour continuer...")


def lancer_navigateur(playwright, headless: bool = False):
    try:
        return playwright.chromium.launch(headless=headless)
    except Exception as exc:
        print("\nImpossible de démarrer Chromium.")
        print("Installez le navigateur avec :")
        print("  python -m playwright install chromium")
        print(f"\nDétail : {str(exc).splitlines()[0]}")
        return None


def connecter_ou_renouveler() -> None:
    print("\nOuverture de Pinterest dans Chromium...")
    print("Connectez-vous normalement dans la fenêtre du navigateur.")
    print("Une fois connecté, revenez ici et appuyez sur Entrée.")
    print("Ne communiquez jamais votre mot de passe ou votre fichier de session.\n")

    with sync_playwright() as p:
        navigateur = lancer_navigateur(p)
        if navigateur is None:
            return
        contexte = navigateur.new_context(locale="fr-FR")
        page = contexte.new_page()
        try:
            page.goto(URL_CONNEXION, wait_until="domcontentloaded", timeout=60000)
            input("\nQuand votre compte Pinterest est ouvert, appuyez sur Entrée ici...")
            # Enregistrement atomique : l'ancien fichier reste intact si l'écriture échoue.
            fd, temporaire = tempfile.mkstemp(
                prefix="pinterest_session_", suffix=".json", dir=str(BASE)
            )
            os.close(fd)
            try:
                contexte.storage_state(path=temporaire)
                os.replace(temporaire, FICHIER_SESSION)
            finally:
                if os.path.exists(temporaire):
                    os.remove(temporaire)
            print(f"\nSession enregistrée : {FICHIER_SESSION.name}")
            print("Le téléchargeur pourra maintenant utiliser cette session.")
        except Exception as exc:
            print(f"\nÉchec de l'enregistrement : {exc}")
        finally:
            navigateur.close()



def detecter_navigateurs() -> list[str]:
    system = platform.system()
    candidats = {
        "Google Chrome": ["google-chrome", "google-chrome-stable", "chrome"],
        "Microsoft Edge": ["msedge", "microsoft-edge", "microsoft-edge-stable"],
        "Mozilla Firefox": ["firefox"],
    }
    trouves = []
    for nom, commandes in candidats.items():
        if any(shutil.which(cmd) for cmd in commandes):
            trouves.append(nom)
            continue
        chemins = []
        home = Path.home()
        if system == "Windows":
            local = Path(os.environ.get("LOCALAPPDATA", home / "AppData/Local"))
            program = Path(os.environ.get("PROGRAMFILES", "C:/Program Files"))
            program_x86 = Path(os.environ.get("PROGRAMFILES(X86)", "C:/Program Files (x86)"))
            if nom == "Google Chrome":
                chemins = [local / "Google/Chrome/Application/chrome.exe", program / "Google/Chrome/Application/chrome.exe", program_x86 / "Google/Chrome/Application/chrome.exe"]
            elif nom == "Microsoft Edge":
                chemins = [program / "Microsoft/Edge/Application/msedge.exe", program_x86 / "Microsoft/Edge/Application/msedge.exe"]
            else:
                chemins = [program / "Mozilla Firefox/firefox.exe", program_x86 / "Mozilla Firefox/firefox.exe"]
        elif system == "Darwin":
            app = {"Google Chrome": "Google Chrome", "Microsoft Edge": "Microsoft Edge", "Mozilla Firefox": "Firefox"}[nom]
            chemins = [Path("/Applications") / f"{app}.app", home / "Applications" / f"{app}.app"]
        if any(path.exists() for path in chemins):
            trouves.append(nom)
    return trouves


def choisir_fichier_session() -> Path | None:
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        chemin = filedialog.askopenfilename(
            title="Sélectionner une exportation de cookies Pinterest",
            filetypes=[("Fichiers pris en charge", "*.json *.txt *.cookies"), ("Tous les fichiers", "*.*")],
        )
        root.destroy()
        return Path(chemin) if chemin else None
    except Exception as exc:
        print(f"Impossible d'ouvrir le sélecteur de fichiers : {exc}")
        return None


def cookies_netscape_vers_playwright(texte: str) -> dict:
    cookies = []
    for ligne in texte.splitlines():
        if not ligne or (ligne.startswith("#") and not ligne.startswith("#HttpOnly_")):
            continue
        if ligne.startswith("#HttpOnly_"):
            ligne = ligne[len("#HttpOnly_"):]
            http_only = True
        else:
            http_only = False
        champs = ligne.split("\t")
        if len(champs) != 7:
            continue
        domaine, _include_subdomains, chemin, secure, expiration, nom, valeur = champs
        domaine = domaine.strip().lower()
        domaine_sans_point = domaine.lstrip(".")
        if domaine_sans_point != "pinterest.com" and not domaine_sans_point.endswith(".pinterest.com"):
            continue
        try:
            expires = float(expiration)
        except ValueError:
            expires = -1
        cookie = {
            "name": nom,
            "value": valeur,
            "domain": domaine,
            "path": chemin or "/",
            "expires": expires,
            "httpOnly": http_only,
            "secure": secure.upper() == "TRUE",
        }
        cookies.append(cookie)
    if not cookies:
        raise ValueError("Aucun cookie Pinterest valide trouvé dans le fichier Netscape.")
    return {"cookies": cookies, "origins": []}


def filtrer_storage_state(donnees: dict) -> dict:
    if not isinstance(donnees, dict) or not isinstance(donnees.get("cookies", []), list):
        raise ValueError("Le fichier JSON n'a pas le format attendu.")
    cookies = []
    for cookie in donnees.get("cookies", []):
        if not isinstance(cookie, dict):
            continue
        domaine = str(cookie.get("domain", "")).lower().lstrip(".")
        if domaine == "pinterest.com" or domaine.endswith(".pinterest.com"):
            if "name" in cookie and "value" in cookie and "path" in cookie:
                cookies.append(cookie)
    origins = []
    for origine in donnees.get("origins", []):
        if not isinstance(origine, dict):
            continue
        nom_origine = str(origine.get("origin", "")).lower()
        if nom_origine == "https://pinterest.com" or nom_origine.endswith(".pinterest.com") and nom_origine.startswith("https://"):
            origins.append(origine)
    if not cookies and not origins:
        raise ValueError("Aucune donnée de session Pinterest trouvée dans ce fichier.")
    return {"cookies": cookies, "origins": origins}


def importer_session_externe() -> None:
    navigateurs = detecter_navigateurs()
    print("\n--- Importation depuis un navigateur ---")
    print("Navigateurs détectés : " + (", ".join(navigateurs) if navigateurs else "aucun détecté"))
    print("\nLa détection ne lit pas les profils ni les cookies du navigateur.")
    print("Pour des raisons de sécurité, les navigateurs protègent leurs cookies localement.")
    print("Exportez volontairement les cookies Pinterest depuis votre navigateur, puis sélectionnez le fichier.")
    print("Formats acceptés : export JSON Playwright (storage_state) ou cookies.txt au format Netscape.")
    print("N'importez jamais un fichier provenant d'une personne ou d'une source inconnue.\n")

    chemin = choisir_fichier_session()
    if chemin is None:
        print("Importation annulée : aucun fichier sélectionné.")
        return
    try:
        texte = chemin.read_text(encoding="utf-8-sig")
        if chemin.suffix.lower() == ".json":
            donnees = filtrer_storage_state(json.loads(texte))
        else:
            donnees = cookies_netscape_vers_playwright(texte)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        print(f"Importation impossible : {exc}")
        return

    nb_cookies = len(donnees.get("cookies", []))
    nb_origines = len(donnees.get("origins", []))
    print(f"\nDonnées Pinterest détectées : {nb_cookies} cookie(s), {nb_origines} origine(s).")
    print("Le fichier sélectionné contient des informations d'authentification sensibles.")
    confirmation = input("Confirmez-vous l'importation et le remplacement de la session actuelle ? (O/N) : ").strip().lower()
    if confirmation not in ("o", "oui", "y", "yes"):
        print("Importation annulée. La session actuelle n'a pas été modifiée.")
        return

    sauvegarde = None
    try:
        if FICHIER_SESSION.exists():
            horodatage = datetime.now().strftime("%Y%m%d_%H%M%S")
            sauvegarde = BASE / f"pinterest_session_backup_{horodatage}.json"
            shutil.copy2(FICHIER_SESSION, sauvegarde)
        fd, temporaire = tempfile.mkstemp(prefix="pinterest_import_", suffix=".json", dir=str(BASE))
        os.close(fd)
        try:
            with open(temporaire, "w", encoding="utf-8") as fichier:
                json.dump(donnees, fichier, ensure_ascii=False, indent=2)
            os.replace(temporaire, FICHIER_SESSION)
        finally:
            if os.path.exists(temporaire):
                os.remove(temporaire)
        print("\nImportation terminée : pinterest_session.json a été mis à jour.")
        if sauvegarde:
            print(f"Ancienne session sauvegardée dans : {sauvegarde.name}")
        print("Testez maintenant la session avec l'option 3 du menu.")
    except OSError as exc:
        print(f"Échec de l'enregistrement : {exc}")
        if sauvegarde:
            print(f"Une copie de l'ancienne session est disponible : {sauvegarde.name}")


def afficher_etat() -> None:
    print("\n--- État du fichier de session ---")
    if not FICHIER_SESSION.exists():
        print("Aucune session enregistrée.")
        print("Utilisez l'option 1 pour vous connecter.")
        return
    try:
        with FICHIER_SESSION.open("r", encoding="utf-8") as fichier:
            donnees = json.load(fichier)
        cookies = donnees.get("cookies", [])
        origines = donnees.get("origins", [])
        print(f"Fichier : {FICHIER_SESSION}")
        print(f"Cookies enregistrés : {len(cookies)}")
        print(f"Origines enregistrées : {len(origines)}")
        print("Format JSON : valide")
        print("Attention : ces données permettent potentiellement d'accéder à votre session.")
    except (OSError, json.JSONDecodeError, AttributeError) as exc:
        print(f"Le fichier de session est illisible ou invalide : {exc}")


def tester_session() -> None:
    if not FICHIER_SESSION.is_file():
        print("\nAucun fichier de session. Utilisez d'abord l'option 1.")
        return

    try:
        with FICHIER_SESSION.open("r", encoding="utf-8") as fichier:
            donnees = json.load(fichier)
        if not isinstance(donnees, dict) or not isinstance(donnees.get("cookies"), list):
            print("\nLe fichier ne semble pas être un état de session Playwright valide.")
            return
    except (OSError, json.JSONDecodeError) as exc:
        print(f"\nImpossible de lire la session : {exc}")
        return

    print("\nOuverture de Pinterest avec la session enregistrée...")
    print("Vérifiez visuellement que votre compte est bien connecté.")
    with sync_playwright() as p:
        navigateur = lancer_navigateur(p)
        if navigateur is None:
            return
        try:
            contexte = navigateur.new_context(
                storage_state=str(FICHIER_SESSION), locale="fr-FR"
            )
            page = contexte.new_page()
            page.goto(URL_ACCUEIL, wait_until="domcontentloaded", timeout=60000)
            input(
                "\nAprès vérification dans le navigateur, appuyez sur Entrée "
                "pour fermer cette fenêtre..."
            )
        except Exception as exc:
            print(f"\nErreur pendant le test : {exc}")
        finally:
            navigateur.close()
    print("\nTest terminé. Si Pinterest demandait de vous connecter,")
    print("utilisez l'option 1 pour renouveler la session.")


def supprimer_session() -> None:
    if not FICHIER_SESSION.exists():
        print("\nAucun fichier de session à supprimer.")
        return
    print("\nATTENTION : la suppression déconnectera le téléchargeur de cette session.")
    confirmation = input("Tapez SUPPRIMER pour confirmer : ").strip()
    if confirmation == "SUPPRIMER":
        try:
            FICHIER_SESSION.unlink()
            print("Fichier de session supprimé.")
        except OSError as exc:
            print(f"Suppression impossible : {exc}")
    else:
        print("Suppression annulée.")


def menu() -> None:
    while True:
        print("\n" + "=" * 54)
        print("       PINTEREST - GESTIONNAIRE DE SESSION")
        print("=" * 54)
        print("1. Se connecter / renouveler la session")
        print("2. Afficher l'état du fichier de session")
        print("3. Tester la session dans Pinterest")
        print("4. Supprimer la session")
        print("5. Ouvrir Pinterest dans le navigateur habituel")
        print("6. Importer une session exportée depuis un navigateur")
        print("0. Quitter")
        choix = input("\nVotre choix : ").strip()

        if choix == "1":
            connecter_ou_renouveler()
            pause()
        elif choix == "2":
            afficher_etat()
            pause()
        elif choix == "3":
            tester_session()
            pause()
        elif choix == "4":
            supprimer_session()
            pause()
        elif choix == "5":
            webbrowser.open(URL_ACCUEIL)
        elif choix == "6":
            importer_session_externe()
            pause()
        elif choix == "0":
            print("Fermeture du gestionnaire.")
            break
        else:
            print("Choix invalide.")
            pause()


if __name__ == "__main__":
    try:
        menu()
    except KeyboardInterrupt:
        print("\nArrêt demandé.")
