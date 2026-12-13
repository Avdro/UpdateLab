import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import urllib.request
import customtkinter as ctk
from dataclasses import dataclass
from tkinter import messagebox

CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0


def get_build_info():
    try:
        base = sys._MEIPASS if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(base, "build_info.json"), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"version": "dev", "repo": ""}


BUILD_INFO = get_build_info()
APP_VERSION = BUILD_INFO.get("version", "dev")
GITHUB_REPO = BUILD_INFO.get("repo", "")

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

ACCENT = "#1f6aa5"
ACCENT_HOVER = "#144870"
BG = "#1a1a1a"
BG_ROW = "#242424"
BG_ROW_ALT = "#2a2a2a"
TEXT = "#e0e0e0"
TEXT_MUTED = "#888888"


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
        return -1, "", "winget не найден. Установите 'App Installer'."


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
        return [], err.strip() or f"Код {code}"
    lines = out.splitlines()
    sep = _find_sep(lines)
    if sep is None:
        return [], None
    updates = []
    for ln in lines[sep + 1:]:
        s = ln.strip()
        if not s or s.startswith("Доступны обновления") or s.lower().startswith("available"):
            continue
        p = parse_upgrade_line(s)
        if p:
            updates.append(p)
    return updates, None


def check_all_programs():
    code, out, err = run_winget(["list", "--accept-source-agreements"])
    if code != 0 and not out.strip():
        return [], err.strip() or f"Код {code}"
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
        return {"error": "repo не задан"}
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
        raise RuntimeError("Самообновление работает только в .exe версии.")
    current_exe = sys.executable
    tmp = tempfile.gettempdir()
    new_exe = os.path.join(tmp, "UpdateLab_new.exe")
    batch = os.path.join(tmp, "updatelab_swap.bat")

    urllib.request.urlretrieve(download_url, new_exe)
    if not os.path.exists(new_exe) or os.path.getsize(new_exe) < 100_000:
        raise RuntimeError("Скачанный файл пуст или повреждён.")

    batch_text = (
        "@echo off\r\n"
        "timeout /t 2 /nobreak >nul\r\n"
        ":retry\r\n"
        'move "%~1" "%~1.old" 2>nul\r\n'
        'if exist "%~1" (\r\n'
        "    timeout /t 1 /nobreak >nul\r\n"
        "    goto retry\r\n"
        ")\r\n"
        'move "%~2" "%~1"\r\n'
        'start "" "%~1"\r\n'
        'del "%~1.old" 2>nul\r\n'
        'del "%~f0"\r\n'
    )
    with open(batch, "w", encoding="ascii") as f:
        f.write(batch_text)

    subprocess.Popen(
        ["cmd", "/c", batch, current_exe, new_exe],
        creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP,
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
        self.check = ctk.CTkCheckBox(self, text="", width=24, checkbox_width=20, checkbox_height=20,
                                     command=self._t, fg_color=ACCENT, hover_color=ACCENT_HOVER,
                                     border_color="#555")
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
            ctk.CTkLabel(self, text=f"→ {pkg.available}", text_color=ACCENT, anchor="center",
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
        self.title("UpdateLab")
        self.geometry("960x640")
        self.minsize(820, 520)
        self.configure(fg_color=BG)

        self.updates = []
        self.all_packages = []
        self.update_rows = []
        self.all_rows = []
        self.updates_loaded = False
        self.all_loaded = False
        self._empty_labels = {"updates": [], "all": []}
        self._available_update = None

        self._build()
        self.refresh("updates")
        threading.Thread(target=self._auto_check_app_update, daemon=True).start()

    def _build(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(18, 2))
        ctk.CTkLabel(header, text="UpdateLab", font=("Segoe UI", 26, "bold"),
                     text_color="#ffffff").pack(anchor="w")
        ctk.CTkLabel(header, text="Менеджер обновлений", font=("Segoe UI", 13),
                     text_color=TEXT_MUTED).pack(anchor="w")

        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.pack(fill="x", padx=20, pady=(12, 8))

        self.btn_refresh = ctk.CTkButton(toolbar, text="Проверить", command=self.refresh_current,
                                         fg_color=ACCENT, hover_color=ACCENT_HOVER,
                                         height=36, corner_radius=10,
                                         font=("Segoe UI", 13, "bold"))
        self.btn_refresh.pack(side="left", padx=(0, 8))

        self.btn_all_update = ctk.CTkButton(toolbar, text="Обновить всё", command=self.update_all,
                                            fg_color="#2b2b2b", hover_color="#3a3a3a",
                                            height=36, corner_radius=10, font=("Segoe UI", 13))
        self.btn_all_update.pack(side="left", padx=(0, 8))

        self.btn_sel_update = ctk.CTkButton(toolbar, text="Обновить выбранное",
                                            command=self.update_selected,
                                            fg_color="#2b2b2b", hover_color="#3a3a3a",
                                            height=36, corner_radius=10, font=("Segoe UI", 13))
        self.btn_sel_update.pack(side="left")

        self.tabview = ctk.CTkTabview(self, fg_color=BG, segmented_button_fg_color="#2b2b2b",
                                      segmented_button_selected_color=ACCENT,
                                      segmented_button_selected_hover_color=ACCENT_HOVER,
                                      command=self._on_tab_change)
        self.tabview.pack(fill="both", expand=True, padx=20, pady=(4, 6))
        self.tab_updates = self.tabview.add("Обновления")
        self.tab_all = self.tabview.add("Все программы")

        self._build_tab_updates()
        self._build_tab_all()

        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.pack(fill="x", padx=20, pady=(0, 10))
        self.status = ctk.CTkLabel(bottom, text="Готово", text_color=TEXT_MUTED,
                                    anchor="w", font=("Segoe UI", 12))
        self.status.pack(side="left", fill="x", expand=True)

        self.btn_app_update = ctk.CTkButton(
            bottom, text=f"v{APP_VERSION}", command=self._on_app_update_click,
            fg_color="#2b2b2b", hover_color="#3a3a3a", height=28, width=140,
            corner_radius=8, font=("Segoe UI", 12),
        )
        self.btn_app_update.pack(side="right")

    def _build_tab_updates(self):
        cols = ctk.CTkFrame(self.tab_updates, fg_color="transparent")
        cols.pack(fill="x", padx=4, pady=(6, 2))
        cols.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(cols, text="", width=24).grid(row=0, column=0, padx=(12, 4))
        for txt, w, anchor, col in [("Название", 0, "w", 1), ("Текущая", 90, "center", 2),
                                     ("Доступна", 90, "center", 3), ("Источник", 90, "center", 4)]:
            kw = {"width": w} if w else {}
            ctk.CTkLabel(cols, text=txt, font=("Segoe UI", 12, "bold"),
                         text_color=TEXT_MUTED, anchor=anchor, **kw
                         ).grid(row=0, column=col, padx=4,
                                sticky="w" if anchor == "w" else "")
        sep = ctk.CTkFrame(self.tab_updates, height=1, fg_color="#333333")
        sep.pack(fill="x", padx=4, pady=(2, 4))
        self.updates_list = ctk.CTkScrollableFrame(self.tab_updates, fg_color="transparent",
                                                    scrollbar_button_color="#333",
                                                    scrollbar_button_hover_color="#444")
        self.updates_list.pack(fill="both", expand=True, padx=4, pady=(0, 4))

    def _build_tab_all(self):
        cols = ctk.CTkFrame(self.tab_all, fg_color="transparent")
        cols.pack(fill="x", padx=4, pady=(6, 2))
        cols.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(cols, text="", width=16).grid(row=0, column=0, padx=(16, 4))
        for txt, w, anchor, col in [("Название", 0, "w", 1), ("Версия", 100, "center", 2),
                                     ("Обновление", 100, "center", 3), ("Источник", 90, "center", 4)]:
            kw = {"width": w} if w else {}
            ctk.CTkLabel(cols, text=txt, font=("Segoe UI", 12, "bold"),
                         text_color=TEXT_MUTED, anchor=anchor, **kw
                         ).grid(row=0, column=col, padx=4,
                                sticky="w" if anchor == "w" else "")
        sep = ctk.CTkFrame(self.tab_all, height=1, fg_color="#333333")
        sep.pack(fill="x", padx=4, pady=(2, 4))
        self.all_list = ctk.CTkScrollableFrame(self.tab_all, fg_color="transparent",
                                                scrollbar_button_color="#333",
                                                scrollbar_button_hover_color="#444")
        self.all_list.pack(fill="both", expand=True, padx=4, pady=(0, 4))

    def _busy(self, b):
        s = "disabled" if b else "normal"
        for btn in (self.btn_refresh, self.btn_all_update, self.btn_sel_update):
            btn.configure(state=s)

    def _on_tab_change(self):
        tab = self.tabview.get()
        if tab == "Обновления":
            self.btn_sel_update.configure(state="normal")
            if not self.updates_loaded:
                self.refresh("updates")
        else:
            self.btn_sel_update.configure(state="disabled")
            if not self.all_loaded:
                self.refresh("all")

    def refresh_current(self):
        tab = "updates" if self.tabview.get() == "Обновления" else "all"
        self.refresh(tab)

    def refresh(self, which):
        self._busy(True)
        self.status.configure(text="Проверка…")
        if which == "updates":
            self._clear_updates_list()
            threading.Thread(target=self._worker_updates, daemon=True).start()
        else:
            self._clear_all_list()
            threading.Thread(target=self._worker_all, daemon=True).start()

    def _clear_updates_list(self):
        for r in self.update_rows:
            r.destroy()
        self.update_rows.clear()
        for w in self._empty_labels["updates"]:
            w.destroy()
        self._empty_labels["updates"].clear()

    def _clear_all_list(self):
        for r in self.all_rows:
            r.destroy()
        self.all_rows.clear()
        for w in self._empty_labels["all"]:
            w.destroy()
        self._empty_labels["all"].clear()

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

    def _done_updates(self, updates, err):
        self._busy(False)
        self.updates = updates
        self.updates_loaded = True
        if err:
            self.status.configure(text=f"Ошибка: {err}")
            messagebox.showerror("Ошибка", err, parent=self)
            return
        if not updates:
            self.status.configure(text="Обновлений нет ✓")
            lb = ctk.CTkLabel(self.updates_list, text="🎉  Все программы обновлены",
                               font=("Segoe UI", 15), text_color=TEXT_MUTED)
            lb.pack(pady=60)
            self._empty_labels["updates"].append(lb)
            return
        for i, u in enumerate(updates):
            row = Row(self.updates_list, u, i)
            row.pack(fill="x", pady=3)
            self.update_rows.append(row)
        self.status.configure(text=f"Найдено обновлений: {len(updates)}")

    def _done_all(self, packages, err):
        self._busy(False)
        self.all_packages = packages
        self.all_loaded = True
        if err:
            self.status.configure(text=f"Ошибка: {err}")
            messagebox.showerror("Ошибка", err, parent=self)
            return
        if not packages:
            self.status.configure(text="Список пуст")
            lb = ctk.CTkLabel(self.all_list, text="winget не вернул программ",
                               font=("Segoe UI", 15), text_color=TEXT_MUTED)
            lb.pack(pady=60)
            self._empty_labels["all"].append(lb)
            return
        for i, p in enumerate(packages):
            row = AllRow(self.all_list, p, i)
            row.pack(fill="x", pady=2)
            self.all_rows.append(row)
        self.status.configure(text=f"Всего программ: {len(packages)}")

    def update_all(self):
        if not self.updates:
            messagebox.showinfo("Инфо", "Сначала нажмите «Проверить».", parent=self)
            return
        if not messagebox.askyesno("Подтверждение",
                                    f"Обновить все пакеты ({len(self.updates)})?", parent=self):
            return
        self._busy(True)
        self.status.configure(text="Обновление всех пакетов…")
        threading.Thread(target=self._worker_all_update, daemon=True).start()

    def _worker_all_update(self):
        code, out, err = run_winget(["upgrade", "--all", "--silent",
                                     "--accept-package-agreements", "--accept-source-agreements"])
        self.after(0, self._after_all_update, code, out, err)

    def _after_all_update(self, code, out, err):
        self._busy(False)
        if code == 0:
            messagebox.showinfo("Готово", "Все обновления установлены.", parent=self)
        else:
            messagebox.showerror("Ошибка", f"{(err or out)[:800]}", parent=self)
        self.updates_loaded = False
        self.all_loaded = False
        self.refresh("updates")

    def update_selected(self):
        selected = [r.pkg for r in self.update_rows if r.checked]
        if not selected:
            messagebox.showinfo("Инфо", "Отметьте галочками нужные программы.", parent=self)
            return
        if not messagebox.askyesno("Подтверждение",
                                    f"Обновить {len(selected)} пакет(ов)?", parent=self):
            return
        self._busy(True)
        threading.Thread(target=self._worker_seq, args=(selected,), daemon=True).start()

    def _worker_seq(self, selected):
        failed, total = [], len(selected)
        for i, u in enumerate(selected, 1):
            self.after(0, lambda n=i, nm=u.name: self.status.configure(
                text=f"Обновление {n}/{total}: {nm}…"))
            code, out, err = run_winget(["upgrade", "--id", u.package_id, "--exact",
                                          "--silent", "--accept-package-agreements",
                                          "--accept-source-agreements"])
            if code != 0:
                failed.append(f"{u.name}: {(err or out)[:200]}")
        self.after(0, self._after_seq, failed, total)

    def _after_seq(self, failed, total):
        self._busy(False)
        if not failed:
            messagebox.showinfo("Готово", f"Обновлено пакетов: {total}.", parent=self)
        else:
            messagebox.showwarning("Ошибки", "\n\n".join(failed[:10]), parent=self)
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
            self.btn_app_update.configure(text="Проверка…", state="disabled")
            threading.Thread(target=self._manual_check, daemon=True).start()

    def _manual_check(self):
        info = check_github_release()
        self.after(0, self._apply_app_update_info, info, True)

    def _apply_app_update_info(self, info, manual):
        self.btn_app_update.configure(state="normal")
        if "error" in info:
            self.btn_app_update.configure(text=f"v{APP_VERSION}", fg_color="#2b2b2b")
            if manual:
                messagebox.showwarning("Обновление приложения",
                                        f"Не удалось проверить обновления:\n{info['error']}",
                                        parent=self)
            return
        latest = info.get("version", "")
        if is_newer(latest, APP_VERSION):
            self._available_update = info
            self.btn_app_update.configure(text=f"⬆ Установить v{latest}", fg_color=ACCENT,
                                           hover_color=ACCENT_HOVER)
            if manual:
                messagebox.showinfo("Доступно обновление",
                                    f"Доступна новая версия UpdateLab: v{latest}\n"
                                    f"Текущая: v{APP_VERSION}\n\nНажмите кнопку ещё раз для установки.",
                                    parent=self)
        else:
            self._available_update = None
            self.btn_app_update.configure(text=f"v{APP_VERSION} ✓", fg_color="#2b2b2b")
            if manual:
                messagebox.showinfo("Обновление приложения",
                                    f"У вас последняя версия: v{APP_VERSION}.", parent=self)

    def _do_app_update(self):
        if not self._available_update or not self._available_update.get("url"):
            messagebox.showerror("Ошибка", "Нет URL для скачивания.", parent=self)
            return
        if not messagebox.askyesno("Обновление приложения",
                                    f"Скачать и установить v{self._available_update['version']}?\n\n"
                                    "Приложение закроется и перезапустится автоматически.",
                                    parent=self):
            return
        try:
            perform_self_update(self._available_update["url"])
        except Exception as e:
            messagebox.showerror("Ошибка обновления", str(e), parent=self)


if __name__ == "__main__":
    App().mainloop()
