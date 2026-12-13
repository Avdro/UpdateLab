"""
UpdateLab — a simple, modern update manager for Windows powered by winget.
Languages: English, Ukrainian, German, Spanish, French.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import urllib.request
import webbrowser
import customtkinter as ctk
import tkinter as tk
from dataclasses import dataclass
from tkinter import messagebox

CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0

# ---------------------------------------------------------------------------
# Translations
# ---------------------------------------------------------------------------
TRANSLATIONS = {
    "en": {
        "menu_file": "File", "menu_view": "View", "menu_help": "Help",
        "menu_exit": "Exit", "menu_check": "Check for Updates",
        "menu_theme": "Theme", "menu_language": "Language",
        "theme_light": "Light", "theme_dark": "Dark",
        "menu_github": "GitHub Page", "menu_about": "About",
        "subtitle": "Update Manager",
        "tab_updates": "Updates", "tab_all": "All Programs",
        "btn_check": "Check", "btn_update_all": "Update All",
        "btn_update_selected": "Update Selected",
        "col_name": "Name", "col_current": "Current", "col_available": "Available",
        "col_source": "Source", "col_version": "Version", "col_update": "Update",
        "status_ready": "Ready", "status_checking": "Checking…",
        "status_no_updates": "No updates available",
        "status_all_updated": "All programs are up to date",
        "status_found_updates": "Found updates: {n}",
        "status_total_programs": "Total programs: {n}",
        "status_empty_list": "List is empty",
        "status_winget_empty": "winget returned no programs",
        "status_updating_all": "Updating all packages…",
        "status_updating_package": "Updating {i}/{n}: {name}…",
        "status_error": "Error: {msg}",
        "status_app_available": "Update to v{version}",
        "status_app_latest": "v{version}",
        "dlg_confirm": "Confirmation", "dlg_done": "Done",
        "dlg_errors": "Errors", "dlg_error": "Error", "dlg_info": "Info",
        "dlg_confirm_update_all": "Update all packages ({n})?",
        "dlg_confirm_update_selected": "Update {n} package(s)?",
        "dlg_confirm_self_update": "Download and install v{version}?\n\nThe app will close and restart automatically.",
        "dlg_done_all": "All updates installed.",
        "dlg_done_selected": "Updated {n} package(s).",
        "dlg_please_check": 'Please click "Check" first.',
        "dlg_select_packages": "Please check the packages you want to update.",
        "dlg_self_update_available": "New version: v{latest}\nCurrent: v{current}\n\nClick the button again to install.",
        "dlg_self_update_latest": "You have the latest version: v{version}.",
        "dlg_self_update_failed": "Failed to check for updates:\n{msg}",
        "dlg_self_update_no_url": "No download URL available.",
        "dlg_self_update_only_frozen": "Self-update is only available in the .exe build.",
        "about_title": "About UpdateLab",
        "about_text": "UpdateLab v{version}\n\nA simple update manager for Windows powered by winget.\n\nGitHub: {repo}",
        "winget_missing": "winget not found. Please install 'App Installer'.",
        "err_code": "Exit code {code}",
    },
    "uk": {
        "menu_file": "Файл", "menu_view": "Вигляд", "menu_help": "Довідка",
        "menu_exit": "Вихід", "menu_check": "Перевірити оновлення",
        "menu_theme": "Тема", "menu_language": "Мова",
        "theme_light": "Світла", "theme_dark": "Темна",
        "menu_github": "Сторінка на GitHub", "menu_about": "Про програму",
        "subtitle": "Менеджер оновлень",
        "tab_updates": "Оновлення", "tab_all": "Усі програми",
        "btn_check": "Перевірити", "btn_update_all": "Оновити все",
        "btn_update_selected": "Оновити вибране",
        "col_name": "Назва", "col_current": "Поточна", "col_available": "Доступна",
        "col_source": "Джерело", "col_version": "Версія", "col_update": "Оновлення",
        "status_ready": "Готово", "status_checking": "Перевірка…",
        "status_no_updates": "Оновлень немає",
        "status_all_updated": "Усі програми оновлено",
        "status_found_updates": "Знайдено оновлень: {n}",
        "status_total_programs": "Усього програм: {n}",
        "status_empty_list": "Список порожній",
        "status_winget_empty": "winget не повернув програм",
        "status_updating_all": "Оновлення всіх пакетів…",
        "status_updating_package": "Оновлення {i}/{n}: {name}…",
        "status_error": "Помилка: {msg}",
        "status_app_available": "Оновити до v{version}",
        "status_app_latest": "v{version}",
        "dlg_confirm": "Підтвердження", "dlg_done": "Готово",
        "dlg_errors": "Помилки", "dlg_error": "Помилка", "dlg_info": "Інформація",
        "dlg_confirm_update_all": "Оновити всі пакети ({n})?",
        "dlg_confirm_update_selected": "Оновити {n} пакет(ів)?",
        "dlg_confirm_self_update": "Завантажити та встановити v{version}?\n\nПрограма закриється та перезапуститься автоматично.",
        "dlg_done_all": "Усі оновлення встановлено.",
        "dlg_done_selected": "Оновлено пакетів: {n}.",
        "dlg_please_check": "Спочатку натисніть «Перевірити».",
        "dlg_select_packages": "Позначте потрібні програми.",
        "dlg_self_update_available": "Нова версія: v{latest}\nПоточна: v{current}\n\nНатисніть кнопку ще раз для встановлення.",
        "dlg_self_update_latest": "У вас остання версія: v{version}.",
        "dlg_self_update_failed": "Не вдалося перевірити оновлення:\n{msg}",
        "dlg_self_update_no_url": "Немає URL для завантаження.",
        "dlg_self_update_only_frozen": "Самооновлення працює лише у .exe версії.",
        "about_title": "Про UpdateLab",
        "about_text": "UpdateLab v{version}\n\nПростий менеджер оновлень для Windows на основі winget.\n\nGitHub: {repo}",
        "winget_missing": "winget не знайдено. Встановіть 'App Installer'.",
        "err_code": "Код виходу {code}",
    },
    "de": {
        "menu_file": "Datei", "menu_view": "Ansicht", "menu_help": "Hilfe",
        "menu_exit": "Beenden", "menu_check": "Nach Updates suchen",
        "menu_theme": "Design", "menu_language": "Sprache",
        "theme_light": "Hell", "theme_dark": "Dunkel",
        "menu_github": "GitHub-Seite", "menu_about": "Über",
        "subtitle": "Update-Manager",
        "tab_updates": "Updates", "tab_all": "Alle Programme",
        "btn_check": "Prüfen", "btn_update_all": "Alle aktualisieren",
        "btn_update_selected": "Ausgewählte aktualisieren",
        "col_name": "Name", "col_current": "Aktuell", "col_available": "Verfügbar",
        "col_source": "Quelle", "col_version": "Version", "col_update": "Update",
        "status_ready": "Bereit", "status_checking": "Prüfe…",
        "status_no_updates": "Keine Updates verfügbar",
        "status_all_updated": "Alle Programme sind aktuell",
        "status_found_updates": "Gefundene Updates: {n}",
        "status_total_programs": "Programme insgesamt: {n}",
        "status_empty_list": "Liste ist leer",
        "status_winget_empty": "winget lieferte keine Programme",
        "status_updating_all": "Aktualisiere alle Pakete…",
        "status_updating_package": "Aktualisiere {i}/{n}: {name}…",
        "status_error": "Fehler: {msg}",
        "status_app_available": "Auf v{version} aktualisieren",
        "status_app_latest": "v{version}",
        "dlg_confirm": "Bestätigung", "dlg_done": "Fertig",
        "dlg_errors": "Fehler", "dlg_error": "Fehler", "dlg_info": "Info",
        "dlg_confirm_update_all": "Alle Pakete ({n}) aktualisieren?",
        "dlg_confirm_update_selected": "{n} Paket(e) aktualisieren?",
        "dlg_confirm_self_update": "v{version} herunterladen und installieren?\n\nDie App wird geschlossen und automatisch neu gestartet.",
        "dlg_done_all": "Alle Updates installiert.",
        "dlg_done_selected": "Aktualisierte Pakete: {n}.",
        "dlg_please_check": 'Bitte zuerst auf „Prüfen" klicken.',
        "dlg_select_packages": "Bitte die zu aktualisierenden Pakete auswählen.",
        "dlg_self_update_available": "Neue Version: v{latest}\nAktuell: v{current}\n\nErneut klicken, um zu installieren.",
        "dlg_self_update_latest": "Sie haben die neueste Version: v{version}.",
        "dlg_self_update_failed": "Update-Prüfung fehlgeschlagen:\n{msg}",
        "dlg_self_update_no_url": "Keine Download-URL verfügbar.",
        "dlg_self_update_only_frozen": "Selbst-Update ist nur in der .exe-Version verfügbar.",
        "about_title": "Über UpdateLab",
        "about_text": "UpdateLab v{version}\n\nEin einfacher Update-Manager für Windows auf Basis von winget.\n\nGitHub: {repo}",
        "winget_missing": "winget nicht gefunden. Bitte 'App Installer' installieren.",
        "err_code": "Exit-Code {code}",
    },
    "es": {
        "menu_file": "Archivo", "menu_view": "Ver", "menu_help": "Ayuda",
        "menu_exit": "Salir", "menu_check": "Buscar actualizaciones",
        "menu_theme": "Tema", "menu_language": "Idioma",
        "theme_light": "Claro", "theme_dark": "Oscuro",
        "menu_github": "Página de GitHub", "menu_about": "Acerca de",
        "subtitle": "Gestor de actualizaciones",
        "tab_updates": "Actualizaciones", "tab_all": "Todos los programas",
        "btn_check": "Comprobar", "btn_update_all": "Actualizar todo",
        "btn_update_selected": "Actualizar seleccionados",
        "col_name": "Nombre", "col_current": "Actual", "col_available": "Disponible",
        "col_source": "Origen", "col_version": "Versión", "col_update": "Actualización",
        "status_ready": "Listo", "status_checking": "Comprobando…",
        "status_no_updates": "No hay actualizaciones disponibles",
        "status_all_updated": "Todos los programas están actualizados",
        "status_found_updates": "Actualizaciones encontradas: {n}",
        "status_total_programs": "Total de programas: {n}",
        "status_empty_list": "La lista está vacía",
        "status_winget_empty": "winget no devolvió programas",
        "status_updating_all": "Actualizando todos los paquetes…",
        "status_updating_package": "Actualizando {i}/{n}: {name}…",
        "status_error": "Error: {msg}",
        "status_app_available": "Actualizar a v{version}",
        "status_app_latest": "v{version}",
        "dlg_confirm": "Confirmación", "dlg_done": "Hecho",
        "dlg_errors": "Errores", "dlg_error": "Error", "dlg_info": "Información",
        "dlg_confirm_update_all": "¿Actualizar todos los paquetes ({n})?",
        "dlg_confirm_update_selected": "¿Actualizar {n} paquete(s)?",
        "dlg_confirm_self_update": "¿Descargar e instalar v{version}?\n\nLa aplicación se cerrará y reiniciará automáticamente.",
        "dlg_done_all": "Todas las actualizaciones instaladas.",
        "dlg_done_selected": "Paquetes actualizados: {n}.",
        "dlg_please_check": 'Primero pulse "Comprobar".',
        "dlg_select_packages": "Marque los paquetes que desea actualizar.",
        "dlg_self_update_available": "Nueva versión: v{latest}\nActual: v{current}\n\nPulse el botón de nuevo para instalar.",
        "dlg_self_update_latest": "Tiene la última versión: v{version}.",
        "dlg_self_update_failed": "Error al comprobar actualizaciones:\n{msg}",
        "dlg_self_update_no_url": "No hay URL de descarga disponible.",
        "dlg_self_update_only_frozen": "La auto-actualización solo funciona en la versión .exe.",
        "about_title": "Acerca de UpdateLab",
        "about_text": "UpdateLab v{version}\n\nUn gestor de actualizaciones simple para Windows basado en winget.\n\nGitHub: {repo}",
        "winget_missing": "winget no encontrado. Instale 'App Installer'.",
        "err_code": "Código de salida {code}",
    },
    "fr": {
        "menu_file": "Fichier", "menu_view": "Affichage", "menu_help": "Aide",
        "menu_exit": "Quitter", "menu_check": "Rechercher des mises à jour",
        "menu_theme": "Thème", "menu_language": "Langue",
        "theme_light": "Clair", "theme_dark": "Sombre",
        "menu_github": "Page GitHub", "menu_about": "À propos",
        "subtitle": "Gestionnaire de mises à jour",
        "tab_updates": "Mises à jour", "tab_all": "Tous les programmes",
        "btn_check": "Vérifier", "btn_update_all": "Tout mettre à jour",
        "btn_update_selected": "Mettre à jour la sélection",
        "col_name": "Nom", "col_current": "Actuelle", "col_available": "Disponible",
        "col_source": "Source", "col_version": "Version", "col_update": "Mise à jour",
        "status_ready": "Prêt", "status_checking": "Vérification…",
        "status_no_updates": "Aucune mise à jour disponible",
        "status_all_updated": "Tous les programmes sont à jour",
        "status_found_updates": "Mises à jour trouvées : {n}",
        "status_total_programs": "Total des programmes : {n}",
        "status_empty_list": "La liste est vide",
        "status_winget_empty": "winget n'a renvoyé aucun programme",
        "status_updating_all": "Mise à jour de tous les paquets…",
        "status_updating_package": "Mise à jour {i}/{n} : {name}…",
        "status_error": "Erreur : {msg}",
        "status_app_available": "Mettre à jour v{version}",
        "status_app_latest": "v{version}",
        "dlg_confirm": "Confirmation", "dlg_done": "Terminé",
        "dlg_errors": "Erreurs", "dlg_error": "Erreur", "dlg_info": "Info",
        "dlg_confirm_update_all": "Mettre à jour tous les paquets ({n}) ?",
        "dlg_confirm_update_selected": "Mettre à jour {n} paquet(s) ?",
        "dlg_confirm_self_update": "Télécharger et installer v{version} ?\n\nL'application va se fermer et redémarrer automatiquement.",
        "dlg_done_all": "Toutes les mises à jour installées.",
        "dlg_done_selected": "Paquets mis à jour : {n}.",
        "dlg_please_check": 'Veuillez d\'abord cliquer sur « Vérifier ».',
        "dlg_select_packages": "Veuillez cocher les paquets à mettre à jour.",
        "dlg_self_update_available": "Nouvelle version : v{latest}\nActuelle : v{current}\n\nCliquez à nouveau pour installer.",
        "dlg_self_update_latest": "Vous avez la dernière version : v{version}.",
        "dlg_self_update_failed": "Échec de la vérification :\n{msg}",
        "dlg_self_update_no_url": "Aucune URL de téléchargement disponible.",
        "dlg_self_update_only_frozen": "L'auto-mise à jour n'est disponible que dans la version .exe.",
        "about_title": "À propos d'UpdateLab",
        "about_text": "UpdateLab v{version}\n\nUn gestionnaire de mises à jour simple pour Windows basé sur winget.\n\nGitHub : {repo}",
        "winget_missing": "winget introuvable. Installez 'App Installer'.",
        "err_code": "Code de sortie {code}",
    },
}

LANGUAGE_NAMES = {
    "en": "English",
    "uk": "Українська",
    "de": "Deutsch",
    "es": "Español",
    "fr": "Français",
}

# ---------------------------------------------------------------------------
# Theme-aware colors (light, dark)
# ---------------------------------------------------------------------------
ACCENT = ("#2563eb", "#3b82f6")
ACCENT_HOVER = ("#1d4ed8", "#2563eb")
ACCENT_TEXT = ("#ffffff", "#ffffff")

BTN_SECONDARY = ("#e5e7eb", "#2b2b2b")
BTN_SECONDARY_HOVER = ("#d1d5db", "#3a3a3a")
BTN_SECONDARY_TEXT = ("#111827", "#e0e0e0")

BG = ("#f3f4f6", "#1a1a1a")
BG_ROW = ("#ffffff", "#242424")
BG_ROW_ALT = ("#f9fafb", "#2a2a2a")

TEXT = ("#111827", "#e0e0e0")
TEXT_MUTED = ("#6b7280", "#888888")

SEPARATOR = ("#e5e7eb", "#333333")
SCROLLBAR = ("#d1d5db", "#333333")
SCROLLBAR_HOVER = ("#9ca3af", "#444444")
CHECKBOX_BORDER = ("#9ca3af", "#555555")

TABVIEW_BG = ("#e5e7eb", "#1f1f1f")
TABVIEW_SELECTED = ("#ffffff", "#3a3a3a")
TABVIEW_SELECTED_HOVER = ("#f9fafb", "#444444")
TABVIEW_UNSELECTED_HOVER = ("#d1d5db", "#2a2a2a")


def _build_info():
    try:
        base = sys._MEIPASS if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(base, "build_info.json"), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"version": "dev", "repo": ""}


BUILD_INFO = _build_info()
APP_VERSION = BUILD_INFO.get("version", "dev")
GITHUB_REPO = BUILD_INFO.get("repo", "")


def _settings_path():
    appdata = os.environ.get("APPDATA") or os.path.expanduser("~")
    return os.path.join(appdata, "UpdateLab", "settings.json")


def load_settings():
    try:
        with open(_settings_path(), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_settings(s):
    try:
        p = _settings_path()
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(s, f, indent=2, ensure_ascii=False)
    except Exception:
        pass


@dataclass
class Package:
    name: str
    package_id: str
    version: str
    available: str = ""
    source: str = ""


def run_winget(args):
    try:
        r = subprocess.run(
            ["winget", *args],
            capture_output=True, text=True, encoding="utf-8",
            errors="replace", creationflags=CREATE_NO_WINDOW,
        )
        return r.returncode, r.stdout, r.stderr
    except FileNotFoundError:
        return -1, "", "WINGET_MISSING"


def is_version(s):
    return bool(re.match(r"^\d+(\.\d+)*$", s)) or s == "Unknown"


def _find_sep(lines):
    for i, ln in enumerate(lines):
        if re.match(r"^[-\s]{10,}$", ln.strip()):
            return i
    return None


def parse_upgrade_line(line):
    tokens = line.split()
    for i in range(len(tokens) - 3):
        if "." not in tokens[i]:
            continue
        if is_version(tokens[i + 1]) and is_version(tokens[i + 2]):
            name = " ".join(tokens[:i])
            if not name:
                continue
            src = tokens[i + 3] if i + 3 < len(tokens) else ""
            return Package(name, tokens[i], tokens[i + 1], tokens[i + 2], src)
    return None


def parse_list_line(line):
    parts = re.split(r"\s{2,}", line.strip())
    if len(parts) < 3:
        return None
    if is_version(parts[-1]):
        return Package(parts[0], parts[1] if len(parts) >= 3 else "", parts[-1])
    if len(parts) >= 4 and is_version(parts[-2]):
        return Package(parts[0], parts[1], parts[-2], "", parts[-1])
    return None


def check_updates():
    code, out, err = run_winget(["upgrade", "--include-unknown"])
    if code != 0 and not out.strip():
        return [], err.strip() or f"CODE:{code}"
    lines = out.splitlines()
    sep = _find_sep(lines)
    if sep is None:
        return [], None
    updates = []
    for ln in lines[sep + 1:]:
        s = ln.strip()
        if not s:
            continue
        low = s.lower()
        if low.startswith("доступны обновления") or low.startswith("available"):
            continue
        p = parse_upgrade_line(s)
        if p:
            updates.append(p)
    return updates, None


def check_all_programs():
    code, out, err = run_winget(["list", "--accept-source-agreements"])
    if code != 0 and not out.strip():
        return [], err.strip() or f"CODE:{code}"
    lines = out.splitlines()
    sep = _find_sep(lines)
    if sep is None:
        return [], None
    packages = []
    for ln in lines[sep + 1:]:
        if not ln.strip():
            continue
        p = parse_list_line(ln)
        if p:
            packages.append(p)
    return packages, None


def _http_get(url, timeout=10):
    req = urllib.request.Request(url, headers={"User-Agent": "UpdateLab"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def check_github_release():
    if not GITHUB_REPO:
        return {"error": "NO_REPO"}
    try:
        data = json.loads(_http_get(f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"))
        tag = data.get("tag_name", "").lstrip("vV")
        url = None
        for a in data.get("assets", []):
            if a["name"].lower().endswith(".exe"):
                url = a["browser_download_url"]
                break
        return {"version": tag, "url": url, "page": data.get("html_url", "")}
    except Exception as e:
        return {"error": str(e)}


def _version_tuple(v):
    try:
        return tuple(int(x) for x in v.split("."))
    except Exception:
        return ()


def is_newer(latest, current):
    if current == "dev" or not latest:
        return False
    a, b = _version_tuple(latest), _version_tuple(current)
    if not a or not b:
        return False
    n = max(len(a), len(b))
    return a + (0,) * (n - len(a)) > b + (0,) * (n - len(b))


def perform_self_update(download_url):
    if not getattr(sys, "frozen", False):
        raise RuntimeError("NOT_FROZEN")

    current_exe = sys.executable
    current_pid = os.getpid()
    tmp = tempfile.gettempdir()
    new_exe = os.path.join(tmp, "UpdateLab_new.exe")
    ps1_script = os.path.join(tmp, "updatelab_swap.ps1")

    urllib.request.urlretrieve(download_url, new_exe)
    if not os.path.exists(new_exe) or os.path.getsize(new_exe) < 100_000:
        raise RuntimeError("BAD_DOWNLOAD")

    cur_ps = current_exe.replace("'", "''")
    new_ps = new_exe.replace("'", "''")

    ps_script = (
        '$ErrorActionPreference = "SilentlyContinue"\n'
        f"$target = '{cur_ps}'\n"
        f"$new = '{new_ps}'\n"
        f"$targetPid = {current_pid}\n"
        "\n"
        "for ($i = 0; $i -lt 60; $i++) {\n"
        "    $p = Get-Process -Id $targetPid -ErrorAction SilentlyContinue\n"
        "    if (-not $p) { break }\n"
        "    Start-Sleep -Milliseconds 500\n"
        "}\n"
        "\n"
        "Start-Sleep -Milliseconds 400\n"
        "\n"
        "$backup = \"$target.old\"\n"
        "Remove-Item -Path $backup -Force -ErrorAction SilentlyContinue\n"
        "for ($i = 0; $i -lt 30; $i++) {\n"
        "    try {\n"
        "        Move-Item -Path $target -Destination $backup -Force -ErrorAction Stop\n"
        "        Move-Item -Path $new -Destination $target -Force -ErrorAction Stop\n"
        "        Remove-Item -Path $backup -Force -ErrorAction SilentlyContinue\n"
        "        Start-Process -FilePath $target\n"
        "        break\n"
        "    } catch {\n"
        "        Start-Sleep -Milliseconds 500\n"
        "    }\n"
        "}\n"
        "\n"
        "Remove-Item -Path $MyInvocation.MyCommand.Path -Force -ErrorAction SilentlyContinue\n"
    )

    with open(ps1_script, "w", encoding="utf-8-sig") as f:
        f.write(ps_script)

    subprocess.Popen(
        ["powershell", "-NoProfile", "-NonInteractive",
         "-ExecutionPolicy", "Bypass", "-File", ps1_script],
        creationflags=(subprocess.DETACHED_PROCESS
                       | subprocess.CREATE_NO_WINDOW
                       | subprocess.CREATE_NEW_PROCESS_GROUP),
        close_fds=True, stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    sys.exit(0)


class Row(ctk.CTkFrame):
    def __init__(self, master, pkg: Package, index):
        super().__init__(master, fg_color=BG_ROW if index % 2 == 0 else BG_ROW_ALT, corner_radius=8)
        self.pkg = pkg
        self.checked = False
        self.grid_columnconfigure(1, weight=1)
        self.check = ctk.CTkCheckBox(
            self, text="", width=24, checkbox_width=20, checkbox_height=20,
            command=self._t, fg_color=ACCENT, hover_color=ACCENT_HOVER,
            border_color=CHECKBOX_BORDER,
        )
        self.check.grid(row=0, column=0, padx=(12, 4), pady=10)
        ctk.CTkLabel(self, text=pkg.name, text_color=TEXT, anchor="w",
                     font=("Segoe UI", 13), wraplength=340
                     ).grid(row=0, column=1, padx=4, pady=10, sticky="ew")
        ctk.CTkLabel(self, text=pkg.version, text_color=TEXT_MUTED, anchor="center",
                     width=90, font=("Segoe UI", 12)
                     ).grid(row=0, column=2, padx=4, pady=10)
        ctk.CTkLabel(self, text=pkg.available, text_color=ACCENT, anchor="center",
                     width=90, font=("Segoe UI", 13, "bold")
                     ).grid(row=0, column=3, padx=4, pady=10)
        ctk.CTkLabel(self, text=pkg.source, text_color=TEXT_MUTED, anchor="center",
                     width=90, font=("Segoe UI", 12)
                     ).grid(row=0, column=4, padx=(4, 12), pady=10)

    def _t(self):
        self.checked = bool(self.check.get())


class AllRow(ctk.CTkFrame):
    def __init__(self, master, pkg: Package, index):
        super().__init__(master, fg_color=BG_ROW if index % 2 == 0 else BG_ROW_ALT, corner_radius=8)
        self.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(self, text=pkg.name, text_color=TEXT, anchor="w",
                     font=("Segoe UI", 13), wraplength=420
                     ).grid(row=0, column=1, padx=(16, 4), pady=8, sticky="ew")
        ctk.CTkLabel(self, text=pkg.version, text_color=TEXT_MUTED, anchor="center",
                     width=100, font=("Segoe UI", 12)
                     ).grid(row=0, column=2, padx=4, pady=8)
        if pkg.available:
            ctk.CTkLabel(self, text=pkg.available, text_color=ACCENT, anchor="center",
                         width=100, font=("Segoe UI", 12, "bold")
                         ).grid(row=0, column=3, padx=4, pady=8)
        else:
            ctk.CTkLabel(self, text="", width=100).grid(row=0, column=3, padx=4, pady=8)
        ctk.CTkLabel(self, text=pkg.source, text_color=TEXT_MUTED, anchor="center",
                     width=90, font=("Segoe UI", 12)
                     ).grid(row=0, column=4, padx=(4, 12), pady=8)


class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.settings = load_settings()
        self.lang = self.settings.get("language", "en")
        if self.lang not in TRANSLATIONS:
            self.lang = "en"
        self.theme = self.settings.get("theme", "light")
        if self.theme not in ("light", "dark"):
            self.theme = "light"
        self.T = TRANSLATIONS[self.lang]

        ctk.set_appearance_mode(self.theme)
        ctk.set_default_color_theme("blue")

        self.title("UpdateLab")
        self.minsize(820, 520)

        self._theme_var = tk.StringVar(value=self.theme)
        self._lang_var = tk.StringVar(value=self.lang)

        self.updates = []
        self.all_packages = []
        self.update_rows = []
        self.all_rows = []
        self.updates_loaded = False
        self.all_loaded = False
        self._empty_labels = {"updates": [], "all": []}
        self._available_update = None
        self._current_tab_is_updates = True

        self._init_geometry()
        self._build_menubar()
        self._build_ui()

        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self.refresh("updates")
        threading.Thread(target=self._auto_check_app_update, daemon=True).start()

    def _init_geometry(self):
        saved = self.settings.get("geometry")
        if saved and self._apply_geometry(saved):
            return
        self.update_idletasks()
        w, h = 960, 640
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x = max(0, (sw - w) // 2)
        y = max(0, (sh - h) // 2)
        self.geometry(f"{w}x{h}+{x}+{y}")

    def _apply_geometry(self, geom):
        try:
            m = re.match(r"^(\d+)x(\d+)\+(-?\d+)\+(-?\d+)$", geom)
            if not m:
                return False
            w, h, x, y = map(int, m.groups())
            if w < 400 or h < 300:
                return False
            sw = self.winfo_screenwidth()
            sh = self.winfo_screenheight()
            if x < -50 or y < -50 or x + w > sw + 100 or y + h > sh + 100:
                return False
            self.geometry(f"{w}x{h}+{x}+{y}")
            return True
        except Exception:
            return False

    def _on_close(self):
        try:
            if self.state() == "normal":
                self.settings["geometry"] = self.wm_geometry()
            save_settings(self.settings)
        except Exception:
            pass
        self.destroy()

    def _menu_colors(self):
        if self.theme == "dark":
            return "#2b2b2b", "#e0e0e0"
        return "#ffffff", "#111827"

    def _build_menubar(self):
        bg, fg = self._menu_colors()
        common = dict(
            tearoff=0, bg=bg, fg=fg,
            activebackground="#2563eb", activeforeground="#ffffff",
            borderwidth=0,
        )
        menubar = tk.Menu(self, bg=bg, fg=fg,
                          activebackground="#2563eb", activeforeground="#ffffff",
                          borderwidth=0)

        file_menu = tk.Menu(menubar, **common)
        file_menu.add_command(label=self.T["menu_check"], command=self.refresh_current)
        file_menu.add_separator()
        file_menu.add_command(label=self.T["menu_exit"], command=self._on_close)
        menubar.add_cascade(label=self.T["menu_file"], menu=file_menu)

        view_menu = tk.Menu(menubar, **common)
        theme_menu = tk.Menu(view_menu, **common)
        theme_menu.add_radiobutton(label=self.T["theme_light"], value="light",
                                    variable=self._theme_var,
                                    command=lambda: self._set_theme("light"))
        theme_menu.add_radiobutton(label=self.T["theme_dark"], value="dark",
                                    variable=self._theme_var,
                                    command=lambda: self._set_theme("dark"))
        view_menu.add_cascade(label=self.T["menu_theme"], menu=theme_menu)

        lang_menu = tk.Menu(view_menu, **common)
        for code, name in LANGUAGE_NAMES.items():
            lang_menu.add_radiobutton(label=name, value=code,
                                       variable=self._lang_var,
                                       command=lambda c=code: self._set_language(c))
        view_menu.add_cascade(label=self.T["menu_language"], menu=lang_menu)
        menubar.add_cascade(label=self.T["menu_view"], menu=view_menu)

        help_menu = tk.Menu(menubar, **common)
        help_menu.add_command(label=self.T["menu_github"], command=self._open_github,
                              state="normal" if GITHUB_REPO else "disabled")
        help_menu.add_command(label=self.T["menu_about"], command=self._show_about)
        menubar.add_cascade(label=self.T["menu_help"], menu=help_menu)

        self.configure(menu=menubar)
        self._menubar = menubar

    def _open_github(self):
        if GITHUB_REPO:
            webbrowser.open(f"https://github.com/{GITHUB_REPO}")

    def _show_about(self):
        messagebox.showinfo(
            self.T["about_title"],
            self.T["about_text"].format(version=APP_VERSION, repo=GITHUB_REPO or "—"),
            parent=self,
        )

    def _set_theme(self, theme):
        if theme == self.theme:
            return
        self.theme = theme
        ctk.set_appearance_mode(theme)
        self.settings["theme"] = theme
        save_settings(self.settings)
        self._build_menubar()

    def _set_language(self, lang):
        if lang == self.lang or lang not in TRANSLATIONS:
            return
        self.lang = lang
        self.T = TRANSLATIONS[lang]
        self.settings["language"] = lang
        save_settings(self.settings)
        self._rebuild_ui()

    def _rebuild_ui(self):
        saved_update = self._available_update
        for w in self.winfo_children():
            w.destroy()
        self._build_menubar()
        self._build_ui()
        self.updates_loaded = False
        self.all_loaded = False
        self.update_rows = []
        self.all_rows = []
        self._empty_labels = {"updates": [], "all": []}
        self._current_tab_is_updates = True
        if saved_update:
            self._available_update = saved_update
            latest = saved_update.get("version", "")
            self.btn_app_update.configure(
                text=self.T["status_app_available"].format(version=latest),
                fg_color=ACCENT, hover_color=ACCENT_HOVER, text_color=ACCENT_TEXT,
            )
        self.refresh("updates")

    def _build_ui(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(18, 2))
        ctk.CTkLabel(header, text="UpdateLab", font=("Segoe UI", 26, "bold"),
                     text_color=TEXT).pack(anchor="w")
        ctk.CTkLabel(header, text=self.T["subtitle"], font=("Segoe UI", 13),
                     text_color=TEXT_MUTED).pack(anchor="w")

        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.pack(fill="x", padx=20, pady=(12, 8))

        self.btn_refresh = ctk.CTkButton(
            toolbar, text=self.T["btn_check"], command=self.refresh_current,
            fg_color=ACCENT, hover_color=ACCENT_HOVER, text_color=ACCENT_TEXT,
            height=36, corner_radius=10, font=("Segoe UI", 13, "bold"),
        )
        self.btn_refresh.pack(side="left", padx=(0, 8))

        self.btn_all_update = ctk.CTkButton(
            toolbar, text=self.T["btn_update_all"], command=self.update_all,
            fg_color=BTN_SECONDARY, hover_color=BTN_SECONDARY_HOVER,
            text_color=BTN_SECONDARY_TEXT,
            height=36, corner_radius=10, font=("Segoe UI", 13),
        )
        self.btn_all_update.pack(side="left", padx=(0, 8))

        self.btn_sel_update = ctk.CTkButton(
            toolbar, text=self.T["btn_update_selected"], command=self.update_selected,
            fg_color=BTN_SECONDARY, hover_color=BTN_SECONDARY_HOVER,
            text_color=BTN_SECONDARY_TEXT,
            height=36, corner_radius=10, font=("Segoe UI", 13),
        )
        self.btn_sel_update.pack(side="left")

        self.tabview = ctk.CTkTabview(
            self, fg_color="transparent",
            segmented_button_fg_color=TABVIEW_BG,
            segmented_button_selected_color=TABVIEW_SELECTED,
            segmented_button_selected_hover_color=TABVIEW_SELECTED_HOVER,
            segmented_button_unselected_color=TABVIEW_BG,
            segmented_button_unselected_hover_color=TABVIEW_UNSELECTED_HOVER,
            text_color=TEXT,
            command=self._on_tab_change,
        )
        self.tabview.pack(fill="both", expand=True, padx=20, pady=(4, 6))
        self.tab_updates = self.tabview.add(self.T["tab_updates"])
        self.tab_all = self.tabview.add(self.T["tab_all"])

        self._build_tab_updates()
        self._build_tab_all()

        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.pack(fill="x", padx=20, pady=(0, 10))
        self.status = ctk.CTkLabel(bottom, text=self.T["status_ready"],
                                    text_color=TEXT_MUTED, anchor="w",
                                    font=("Segoe UI", 12))
        self.status.pack(side="left", fill="x", expand=True)

        self.btn_app_update = ctk.CTkButton(
            bottom, text=f"v{APP_VERSION}", command=self._on_app_update_click,
            fg_color=BTN_SECONDARY, hover_color=BTN_SECONDARY_HOVER,
            text_color=BTN_SECONDARY_TEXT, height=28, width=200, corner_radius=8,
            font=("Segoe UI", 12),
        )
        self.btn_app_update.pack(side="right")

    def _build_tab_updates(self):
        cols = ctk.CTkFrame(self.tab_updates, fg_color="transparent")
        cols.pack(fill="x", padx=4, pady=(6, 2))
        cols.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(cols, text="", width=24).grid(row=0, column=0, padx=(12, 4))
        headers = [
            (self.T["col_name"], 0, "w", 1),
            (self.T["col_current"], 90, "center", 2),
            (self.T["col_available"], 90, "center", 3),
            (self.T["col_source"], 90, "center", 4),
        ]
        for txt, w, anchor, col in headers:
            kw = {"width": w} if w else {}
            ctk.CTkLabel(cols, text=txt, font=("Segoe UI", 12, "bold"),
                         text_color=TEXT_MUTED, anchor=anchor, **kw
                         ).grid(row=0, column=col, padx=4,
                                sticky="w" if anchor == "w" else "")
        sep = ctk.CTkFrame(self.tab_updates, height=1, fg_color=SEPARATOR)
        sep.pack(fill="x", padx=4, pady=(2, 4))
        self.updates_list = ctk.CTkScrollableFrame(
            self.tab_updates, fg_color="transparent",
            scrollbar_button_color=SCROLLBAR,
            scrollbar_button_hover_color=SCROLLBAR_HOVER,
        )
        self.updates_list.pack(fill="both", expand=True, padx=4, pady=(0, 4))

    def _build_tab_all(self):
        cols = ctk.CTkFrame(self.tab_all, fg_color="transparent")
        cols.pack(fill="x", padx=4, pady=(6, 2))
        cols.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(cols, text="", width=16).grid(row=0, column=0, padx=(16, 4))
        headers = [
            (self.T["col_name"], 0, "w", 1),
            (self.T["col_version"], 100, "center", 2),
            (self.T["col_update"], 100, "center", 3),
            (self.T["col_source"], 90, "center", 4),
        ]
        for txt, w, anchor, col in headers:
            kw = {"width": w} if w else {}
            ctk.CTkLabel(cols, text=txt, font=("Segoe UI", 12, "bold"),
                         text_color=TEXT_MUTED, anchor=anchor, **kw
                         ).grid(row=0, column=col, padx=4,
                                sticky="w" if anchor == "w" else "")
        sep = ctk.CTkFrame(self.tab_all, height=1, fg_color=SEPARATOR)
        sep.pack(fill="x", padx=4, pady=(2, 4))
        self.all_list = ctk.CTkScrollableFrame(
            self.tab_all, fg_color="transparent",
            scrollbar_button_color=SCROLLBAR,
            scrollbar_button_hover_color=SCROLLBAR_HOVER,
        )
        self.all_list.pack(fill="both", expand=True, padx=4, pady=(0, 4))

    def _busy(self, b):
        s = "disabled" if b else "normal"
        for btn in (self.btn_refresh, self.btn_all_update, self.btn_sel_update):
            btn.configure(state=s)

    def _set_status(self, text):
        self.status.configure(text=text)

    def _on_tab_change(self):
        is_updates = self.tabview.get() == self.T["tab_updates"]
        self._current_tab_is_updates = is_updates
        self.btn_sel_update.configure(state="normal" if is_updates else "disabled")
        if is_updates and not self.updates_loaded:
            self.refresh("updates")
        elif not is_updates and not self.all_loaded:
            self.refresh("all")

    def refresh_current(self):
        self.refresh("updates" if self._current_tab_is_updates else "all")

    def _clear_updates(self):
        for r in self.update_rows:
            r.destroy()
        self.update_rows.clear()
        for w in self._empty_labels["updates"]:
            w.destroy()
        self._empty_labels["updates"].clear()

    def _clear_all(self):
        for r in self.all_rows:
            r.destroy()
        self.all_rows.clear()
        for w in self._empty_labels["all"]:
            w.destroy()
        self._empty_labels["all"].clear()

    def refresh(self, which):
        self._busy(True)
        self._set_status(self.T["status_checking"])
        if which == "updates":
            self._clear_updates()
            threading.Thread(target=self._worker_updates, daemon=True).start()
        else:
            self._clear_all()
            threading.Thread(target=self._worker_all, daemon=True).start()

    def _worker_updates(self):
        updates, err = check_updates()
        self.after(0, self._done_updates, updates, err)

    def _worker_all(self):
        packages, err = check_all_programs()
        updates, _ = check_updates()
        upd_map = {u.package_id: u.available for u in updates}
        for p in packages:
            if p.package_id in upd_map:
                p.available = upd_map[p.package_id]
        self.after(0, self._done_all, packages, err)

    def _translate_error(self, err):
        if err == "WINGET_MISSING":
            return self.T["winget_missing"]
        if err and err.startswith("CODE:"):
            return self.T["err_code"].format(code=err.split(":", 1)[1])
        return err or ""

    def _done_updates(self, updates, err):
        self._busy(False)
        self.updates = updates
        self.updates_loaded = True
        if err:
            msg = self._translate_error(err)
            self._set_status(self.T["status_error"].format(msg=msg))
            messagebox.showerror(self.T["dlg_error"], msg, parent=self)
            return
        if not updates:
            self._set_status(self.T["status_no_updates"])
            lb = ctk.CTkLabel(self.updates_list, text=self.T["status_all_updated"],
                               font=("Segoe UI", 15), text_color=TEXT_MUTED)
            lb.pack(pady=60)
            self._empty_labels["updates"].append(lb)
            return
        for i, u in enumerate(updates):
            row = Row(self.updates_list, u, i)
            row.pack(fill="x", pady=3)
            self.update_rows.append(row)
        self._set_status(self.T["status_found_updates"].format(n=len(updates)))

    def _done_all(self, packages, err):
        self._busy(False)
        self.all_packages = packages
        self.all_loaded = True
        if err:
            msg = self._translate_error(err)
            self._set_status(self.T["status_error"].format(msg=msg))
            messagebox.showerror(self.T["dlg_error"], msg, parent=self)
            return
        if not packages:
            self._set_status(self.T["status_empty_list"])
            lb = ctk.CTkLabel(self.all_list, text=self.T["status_winget_empty"],
                               font=("Segoe UI", 15), text_color=TEXT_MUTED)
            lb.pack(pady=60)
            self._empty_labels["all"].append(lb)
            return
        for i, p in enumerate(packages):
            row = AllRow(self.all_list, p, i)
            row.pack(fill="x", pady=2)
            self.all_rows.append(row)
        self._set_status(self.T["status_total_programs"].format(n=len(packages)))

    def update_all(self):
        if not self.updates:
            messagebox.showinfo(self.T["dlg_info"], self.T["dlg_please_check"], parent=self)
            return
        if not messagebox.askyesno(self.T["dlg_confirm"],
                                    self.T["dlg_confirm_update_all"].format(n=len(self.updates)),
                                    parent=self):
            return
        self._busy(True)
        self._set_status(self.T["status_updating_all"])
        threading.Thread(target=self._worker_all_update, daemon=True).start()

    def _worker_all_update(self):
        code, out, err = run_winget(["upgrade", "--all", "--silent",
                                     "--accept-package-agreements", "--accept-source-agreements"])
        self.after(0, self._after_all_update, code, out, err)

    def _after_all_update(self, code, out, err):
        self._busy(False)
        if code == 0:
            messagebox.showinfo(self.T["dlg_done"], self.T["dlg_done_all"], parent=self)
        else:
            msg = self._translate_error(err.strip() if err else out[:800])
            messagebox.showerror(self.T["dlg_error"], msg, parent=self)
        self.updates_loaded = False
        self.all_loaded = False
        self.refresh("updates")

    def update_selected(self):
        selected = [r.pkg for r in self.update_rows if r.checked]
        if not selected:
            messagebox.showinfo(self.T["dlg_info"], self.T["dlg_select_packages"], parent=self)
            return
        if not messagebox.askyesno(self.T["dlg_confirm"],
                                    self.T["dlg_confirm_update_selected"].format(n=len(selected)),
                                    parent=self):
            return
        self._busy(True)
        threading.Thread(target=self._worker_seq, args=(selected,), daemon=True).start()

    def _worker_seq(self, selected):
        failed, total = [], len(selected)
        for i, u in enumerate(selected, 1):
            self.after(0, lambda n=i, nm=u.name: self._set_status(
                self.T["status_updating_package"].format(i=n, n=total, name=nm)))
            code, out, err = run_winget(["upgrade", "--id", u.package_id, "--exact",
                                          "--silent", "--accept-package-agreements",
                                          "--accept-source-agreements"])
            if code != 0:
                failed.append(f"{u.name}: {(err or out)[:200]}")
        self.after(0, self._after_seq, failed, total)

    def _after_seq(self, failed, total):
        self._busy(False)
        if not failed:
            messagebox.showinfo(self.T["dlg_done"],
                                 self.T["dlg_done_selected"].format(n=total), parent=self)
        else:
            messagebox.showwarning(self.T["dlg_errors"], "\n\n".join(failed[:10]), parent=self)
        self.updates_loaded = False
        self.all_loaded = False
        self.refresh("updates")

    def _auto_check_app_update(self):
        info = check_github_release()
        self.after(0, self._apply_app_update_info, info, False)

    def _on_app_update_click(self):
        if self._available_update:
            self._do_app_update()
        else:
            self.btn_app_update.configure(text="…", state="disabled")
            threading.Thread(target=self._manual_check, daemon=True).start()

    def _manual_check(self):
        info = check_github_release()
        self.after(0, self._apply_app_update_info, info, True)

    def _apply_app_update_info(self, info, manual):
        self.btn_app_update.configure(state="normal")
        if "error" in info:
            self.btn_app_update.configure(
                text=f"v{APP_VERSION}",
                fg_color=BTN_SECONDARY, hover_color=BTN_SECONDARY_HOVER,
                text_color=BTN_SECONDARY_TEXT,
            )
            if manual:
                messagebox.showwarning(self.T["about_title"],
                                        self.T["dlg_self_update_failed"].format(msg=info["error"]),
                                        parent=self)
            return
        latest = info.get("version", "")
        if is_newer(latest, APP_VERSION):
            self._available_update = info
            self.btn_app_update.configure(
                text=self.T["status_app_available"].format(version=latest),
                fg_color=ACCENT, hover_color=ACCENT_HOVER, text_color=ACCENT_TEXT,
            )
            if manual:
                messagebox.showinfo(
                    self.T["about_title"],
                    self.T["dlg_self_update_available"].format(latest=latest, current=APP_VERSION),
                    parent=self,
                )
        else:
            self._available_update = None
            self.btn_app_update.configure(
                text=self.T["status_app_latest"].format(version=APP_VERSION),
                fg_color=BTN_SECONDARY, hover_color=BTN_SECONDARY_HOVER,
                text_color=BTN_SECONDARY_TEXT,
            )
            if manual:
                messagebox.showinfo(
                    self.T["about_title"],
                    self.T["dlg_self_update_latest"].format(version=APP_VERSION),
                    parent=self,
                )

    def _do_app_update(self):
        if not self._available_update or not self._available_update.get("url"):
            messagebox.showerror(self.T["dlg_error"], self.T["dlg_self_update_no_url"], parent=self)
            return
        if not messagebox.askyesno(
            self.T["dlg_confirm"],
            self.T["dlg_confirm_self_update"].format(version=self._available_update["version"]),
            parent=self,
        ):
            return
        try:
            perform_self_update(self._available_update["url"])
        except RuntimeError as e:
            if str(e) == "NOT_FROZEN":
                msg = self.T["dlg_self_update_only_frozen"]
            elif str(e) == "BAD_DOWNLOAD":
                msg = self.T["dlg_self_update_failed"].format(msg="Bad download")
            else:
                msg = str(e)
            messagebox.showerror(self.T["dlg_error"], msg, parent=self)
        except Exception as e:
            messagebox.showerror(self.T["dlg_error"], str(e), parent=self)


if __name__ == "__main__":
    App().mainloop()
