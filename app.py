import os
import tempfile
import threading
import subprocess
import sys
from tkinter import filedialog, messagebox
import customtkinter as ctk
from customtkinter import ThemeManager, set_default_color_theme
import pyzipper


# ============================================================
# فونت
# ============================================================
FONT_FAMILY = "Tahoma"  # روی ویندوز همیشه موجود و فارسی رو خوب نشان می‌دهد

def get_font(size=16, weight="normal"):
    return ctk.CTkFont(family=FONT_FAMILY, size=size, weight=weight)


# ============================================================
# تم قرمز — درجا و امن
# ============================================================
def setup_red_theme():
    """رنگ‌های آبی تم پیش‌فرض را با قرمز جایگزین می‌کند، بدون حذف هیچ کلیدی."""
    try:
        if ThemeManager.theme is None:
            set_default_color_theme("blue")

        theme = ThemeManager.theme

        # ❗ کلیدهای CTkFont را تضمین کن (رفع KeyError: 'size')
        if "CTkFont" not in theme or not isinstance(theme["CTkFont"], dict):
            theme["CTkFont"] = {}
        for k, v in [
            ("size", 15),
            ("family", "Roboto"),
            ("weight", "normal"),
            ("slant", "roman"),
            ("underline", False),
            ("overstrike", False),
        ]:
            theme["CTkFont"].setdefault(k, v)

        # ❗ اطمینان از وجود کلیدهای مورد نیاز CTkTextbox و CTkScrollableFrame
        for section, defaults in [
            ("CTkTextbox", {
                "scrollbar_button_color": ["#c0392b", "#a93226"],
                "scrollbar_button_hover_color": ["#e74c3c", "#c0392b"],
            }),
            ("CTkScrollableFrame", {
                "label_fg_color": ["gray90", "gray18"],
            }),
            ("CTkScrollbar", {
                "button_color": ["#c0392b", "#a93226"],
                "button_hover_color": ["#e74c3c", "#c0392b"],
            }),
        ]:
            if section not in theme or not isinstance(theme[section], dict):
                theme[section] = {}
            for k, v in defaults.items():
                theme[section].setdefault(k, v)

        # جایگزینی رنگ آبی → قرمز
        replacements = {
            "#3b8ed0": "#c0392b",
            "#36719f": "#a93226",
            "#1f6aa5": "#8e2a1f",
            "#3e8bcb": "#e74c3c",
            "#14375e": "#5a1810",
            "#3a7ebf": "#c0392b",
            "#325882": "#a93226",
            "#93c7eb": "#f5b7b1",
            "#144870": "#5a1810",
            "#2e5c8a": "#8e2a1f",
        }

        def walk(node):
            if isinstance(node, dict):
                for k in list(node.keys()):
                    v = node[k]
                    if isinstance(v, str):
                        lv = v.lower()
                        if lv in replacements:
                            node[k] = replacements[lv]
                    elif isinstance(v, (dict, list)):
                        walk(v)
            elif isinstance(node, list):
                for i, item in enumerate(node):
                    if isinstance(item, str):
                        li = item.lower()
                        if li in replacements:
                            node[i] = replacements[li]
                    elif isinstance(item, (dict, list)):
                        walk(item)

        walk(theme)
    except Exception as e:
        print(f"[WinQZX] theme setup warning: {e}")


# ============================================================
# منطق فایل
# ============================================================
def create_qzx(files, output_path, password=None, progress_cb=None):
    total = len(files)
    with pyzipper.AESZipFile(
        output_path, 'w',
        compression=pyzipper.ZIP_LZMA,
        encryption=pyzipper.WZ_AES if password else None,
    ) as zf:
        if password:
            zf.setpassword(password.encode('utf-8'))
        existing_names = set()
        for i, file_path in enumerate(files):
            arcname = os.path.basename(file_path)
            base, ext = os.path.splitext(arcname)
            counter = 1
            while arcname in existing_names:
                arcname = f"{base}_{counter}{ext}"
                counter += 1
            existing_names.add(arcname)
            zf.write(file_path, arcname)
            if progress_cb:
                progress_cb((i + 1) / total, f"در حال فشرده‌سازی: {arcname}")


def extract_qzx(qzx_path, output_dir, password=None, progress_cb=None):
    with pyzipper.AESZipFile(qzx_path, 'r') as zf:
        if password:
            zf.setpassword(password.encode('utf-8'))
        names = zf.namelist()
        total = len(names) or 1
        for i, name in enumerate(names):
            zf.extract(name, output_dir)
            if progress_cb:
                progress_cb((i + 1) / total, f"استخراج: {name}")


def list_qzx_contents(qzx_path, password=None):
    with pyzipper.AESZipFile(qzx_path, 'r') as zf:
        if password:
            zf.setpassword(password.encode('utf-8'))
        result = []
        for info in zf.infolist():
            result.append({
                "name": info.filename,
                "size": info.file_size,
                "compressed": info.compress_size,
                "encrypted": bool(info.flag_bits & 0x1),
            })
        return result


def human_size(n):
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} PB"


def open_file_os(path):
    try:
        if sys.platform == "win32":
            os.startfile(path)
        elif sys.platform == "darwin":
            subprocess.call(["open", path])
        else:
            subprocess.call(["xdg-open", path])
    except Exception as e:
        messagebox.showerror("خطا", f"باز کردن فایل ناموفق بود:\n{e}")


# ============================================================
# Splash Screen
# ============================================================
class SplashScreen(ctk.CTkToplevel):
    def __init__(self, parent, on_done):
        super().__init__(parent)
        self.on_done = on_done
        self.resizable(False, False)
        try:
            self.overrideredirect(True)
            self.attributes("-topmost", True)
        except Exception:
            pass

        self.update_idletasks()
        w, h = 540, 320
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")

        frame = ctk.CTkFrame(self, corner_radius=20,
                             fg_color=("gray90", "gray12"))
        frame.pack(fill="both", expand=True, padx=3, pady=3)

        ctk.CTkLabel(frame, text="WinQZX",
                     font=get_font(38, "bold")).pack(pady=(48, 4))
        ctk.CTkLabel(frame, text="مخفی‌کننده و رمزنگار فایل",
                     font=get_font(16)).pack(pady=(0, 28))

        self.progress = ctk.CTkProgressBar(frame, width=420, height=16)
        self.progress.set(0)
        self.progress.pack(pady=(8, 8))

        self.status = ctk.CTkLabel(frame, text="در حال آماده‌سازی...",
                                   font=get_font(15))
        self.status.pack(pady=(0, 22))

        self._progress_value = 0.0
        self._steps = [
            (0.20, "بارگذاری کتابخانه‌ها..."),
            (0.40, "اعمال تم قرمز..."),
            (0.60, "ساخت رابط کاربری..."),
            (0.80, "آماده‌سازی تب‌ها..."),
            (1.00, "آماده!"),
        ]
        self._step_idx = 0
        self.after(200, self._animate)

    def _animate(self):
        try:
            if self._step_idx >= len(self._steps):
                self.after(300, self._finish)
                return
            target, msg = self._steps[self._step_idx]
            self.status.configure(text=msg)
            self._tick(target)
        except Exception:
            self._finish()

    def _tick(self, target):
        if self._progress_value < target:
            self._progress_value = min(self._progress_value + 0.025, target)
            try:
                self.progress.set(self._progress_value)
            except Exception:
                return
            self.after(15, lambda: self._tick(target))
        else:
            self._step_idx += 1
            self.after(100, self._animate)

    def _finish(self):
        try:
            self.destroy()
        except Exception:
            pass
        try:
            self.on_done()
        except Exception as e:
            print(f"[WinQZX] splash finish error: {e}")


# ============================================================
# برنامه اصلی
# ============================================================
class WinQZXApp(ctk.CTk):
    def __init__(self):
        setup_red_theme()
        super().__init__()
        ctk.set_appearance_mode("Dark")

        self.withdraw()
        self.title("WinQZX")
        self.geometry("960x850")
        self.minsize(900, 750)

        try:
            self.iconbitmap("icon.ico")
        except Exception:
            pass

        self._build_ui()
        self.splash = SplashScreen(self, on_done=self._show_main)

    def _show_main(self):
        try:
            self.deiconify()
            self.lift()
            self.focus_force()
        except Exception as e:
            print(f"[WinQZX] show main error: {e}")

    # --------------------------------------------------------
    def _build_ui(self):
        header = ctk.CTkFrame(self, corner_radius=0,
                              fg_color=("gray85", "gray12"))
        header.pack(fill="x", side="top")

        self.theme_switch = ctk.CTkSegmentedButton(
            header, values=["Dark", "Light", "System"],
            command=self.change_theme, width=300, font=get_font(15),
        )
        self.theme_switch.set("Dark")
        self.theme_switch.pack(side="left", padx=18, pady=14)

        ctk.CTkLabel(header, text="WinQZX",
                     font=get_font(26, "bold")).pack(side="right", padx=24)

        self.tabview = ctk.CTkTabview(
            self, corner_radius=12,
            segmented_button_font=get_font(17, "bold"),
        )
        self.tabview.pack(fill="both", expand=True, padx=22, pady=22)

        self.tab_create = self.tabview.add("ساخت .qzx")
        self.tab_extract = self.tabview.add("رمزگشایی .qzx")
        self.tab_preview = self.tabview.add("نمایش محتویات")
        self.tab_encrypt = self.tabview.add("رمزنگاری فایل")

        self.build_create_tab()
        self.build_extract_tab()
        self.build_preview_tab()
        self.build_encrypt_tab()

        self.status = ctk.CTkLabel(
            self, text="آماده", anchor="e", font=get_font(14),
            fg_color=("gray80", "gray20"), corner_radius=6,
        )
        self.status.pack(fill="x", padx=22, pady=(0, 14), ipady=5)

    def change_theme(self, value):
        ctk.set_appearance_mode(
            {"Dark": "Dark", "Light": "Light", "System": "System"}[value])

    def set_status(self, text):
        self.status.configure(text=text)

    def make_progress_bar(self, parent):
        bar = ctk.CTkProgressBar(parent)
        bar.set(0)
        return bar

    # ========================================================
    # تب ۱: ساخت .qzx
    # ========================================================
    def build_create_tab(self):
        tab = self.tab_create
        tab.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(tab, text="فایل‌ها را برای فشرده‌سازی و رمزنگاری انتخاب کنید",
                     font=get_font(18, "bold"), anchor="e").grid(
            row=0, column=0, sticky="ew", padx=12, pady=(14, 8))

        self.create_files_list = ctk.CTkTextbox(tab, height=170, font=get_font(15))
        self.create_files_list.grid(row=1, column=0, sticky="ew", padx=12)

        btn_row = ctk.CTkFrame(tab, fg_color="transparent")
        btn_row.grid(row=2, column=0, sticky="ew", padx=12, pady=10)
        ctk.CTkButton(btn_row, text="➕ افزودن فایل‌ها", font=get_font(16),
                      command=self.pick_files_for_create).pack(side="right", padx=4)
        ctk.CTkButton(btn_row, text="🗑 پاک کردن لیست", font=get_font(16),
                      fg_color="gray40", hover_color="gray30",
                      command=self.clear_files_list).pack(side="right", padx=4)

        out_row = ctk.CTkFrame(tab, fg_color="transparent")
        out_row.grid(row=3, column=0, sticky="ew", padx=12, pady=8)
        ctk.CTkLabel(out_row, text="مسیر فایل خروجی (.qzx):", width=230,
                     font=get_font(16), anchor="e").pack(side="right")
        ctk.CTkButton(out_row, text="انتخاب", width=90, font=get_font(15),
                      command=self.pick_output_for_create).pack(side="right", padx=4)
        self.create_output_entry = ctk.CTkEntry(
            out_row, placeholder_text="C:/path/to/output.qzx",
            font=get_font(15), justify="right")
        self.create_output_entry.pack(side="right", fill="x", expand=True, padx=6)

        pwd_row = ctk.CTkFrame(tab, fg_color="transparent")
        pwd_row.grid(row=4, column=0, sticky="ew", padx=12, pady=8)
        ctk.CTkLabel(pwd_row, text="رمز عبور (اختیاری):", width=230,
                     font=get_font(16), anchor="e").pack(side="right")
        self.create_show_pwd = ctk.CTkCheckBox(
            pwd_row, text="نمایش", font=get_font(15),
            command=self.toggle_create_pwd)
        self.create_show_pwd.pack(side="right", padx=6)
        self.create_password_entry = ctk.CTkEntry(
            pwd_row, placeholder_text="خالی = بدون رمز",
            show="•", font=get_font(15), justify="right")
        self.create_password_entry.pack(side="right", fill="x", expand=True, padx=6)

        self.create_btn = ctk.CTkButton(
            tab, text="🔒 ساخت فایل .qzx", height=52,
            font=get_font(19, "bold"), command=self.run_create)
        self.create_btn.grid(row=5, column=0, sticky="ew", padx=12, pady=(18, 6))

        self.create_progress = self.make_progress_bar(tab)
        self.create_progress.grid(row=6, column=0, sticky="ew", padx=12, pady=6)

        self.create_files = []

    def toggle_create_pwd(self):
        self.create_password_entry.configure(
            show="" if self.create_show_pwd.get() else "•")

    def pick_files_for_create(self):
        files = filedialog.askopenfilenames(title="انتخاب فایل‌ها")
        if files:
            self.create_files.extend([f for f in files if f not in self.create_files])
            self.refresh_files_list()

    def clear_files_list(self):
        self.create_files = []
        self.refresh_files_list()

    def refresh_files_list(self):
        self.create_files_list.delete("1.0", "end")
        for f in self.create_files:
            self.create_files_list.insert("end", f + "\n")

    def pick_output_for_create(self):
        path = filedialog.asksaveasfilename(
            title="ذخیره فایل .qzx", defaultextension=".qzx",
            filetypes=[("QZX Archive", "*.qzx"), ("All Files", "*.*")])
        if path:
            self.create_output_entry.delete(0, "end")
            self.create_output_entry.insert(0, path)

    def run_create(self):
        if not self.create_files:
            messagebox.showwarning("توجه", "حداقل یک فایل انتخاب کنید.")
            return
        out = self.create_output_entry.get().strip()
        if not out:
            messagebox.showwarning("توجه", "مسیر خروجی را مشخص کنید.")
            return
        if not out.lower().endswith(".qzx"):
            out += ".qzx"
        pwd = self.create_password_entry.get().strip() or None
        self.create_btn.configure(state="disabled", text="در حال ساخت...")
        threading.Thread(
            target=self._do_create, args=(list(self.create_files), out, pwd),
            daemon=True).start()

    def _do_create(self, files, out, pwd):
        def cb(frac, msg):
            self.create_progress.set(frac)
            self.set_status(msg)
        try:
            create_qzx(files, out, pwd, progress_cb=cb)
            self.after(0, lambda: self._create_done(out, pwd))
        except Exception as e:
            self.after(0, lambda: self._create_error(e))

    def _create_done(self, out, pwd):
        self.create_btn.configure(state="normal", text="🔒 ساخت فایل .qzx")
        self.create_progress.set(1)
        enc = "با رمز" if pwd else "بدون رمز"
        self.set_status(f"✅ ساخته شد ({enc}): {out}")
        messagebox.showinfo("موفق", f"فایل .qzx ساخته شد:\n{out}")

    def _create_error(self, e):
        self.create_btn.configure(state="normal", text="🔒 ساخت فایل .qzx")
        self.create_progress.set(0)
        self.set_status("❌ خطا در ساخت فایل")
        messagebox.showerror("خطا", f"ساخت فایل ناموفق بود:\n{e}")

    # ========================================================
    # تب ۲: رمزگشایی .qzx
    # ========================================================
    def build_extract_tab(self):
        tab = self.tab_extract
        tab.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(tab, text="فایل‌های .qzx را برای رمزگشایی انتخاب کنید",
                     font=get_font(18, "bold"), anchor="e").grid(
            row=0, column=0, sticky="ew", padx=12, pady=(14, 8))

        self.extract_files_list = ctk.CTkTextbox(tab, height=170, font=get_font(15))
        self.extract_files_list.grid(row=1, column=0, sticky="ew", padx=12)

        btn_row = ctk.CTkFrame(tab, fg_color="transparent")
        btn_row.grid(row=2, column=0, sticky="ew", padx=12, pady=10)
        ctk.CTkButton(btn_row, text="➕ افزودن .qzx", font=get_font(16),
                      command=self.pick_qzx_for_extract).pack(side="right", padx=4)
        ctk.CTkButton(btn_row, text="🗑 پاک کردن لیست", font=get_font(16),
                      fg_color="gray40", hover_color="gray30",
                      command=self.clear_extract_list).pack(side="right", padx=4)

        d_row = ctk.CTkFrame(tab, fg_color="transparent")
        d_row.grid(row=3, column=0, sticky="ew", padx=12, pady=8)
        ctk.CTkLabel(d_row, text="پوشه خروجی:", width=230,
                     font=get_font(16), anchor="e").pack(side="right")
        ctk.CTkButton(d_row, text="انتخاب", width=90, font=get_font(15),
                      command=self.pick_output_dir_for_extract).pack(side="right", padx=4)
        self.extract_output_entry = ctk.CTkEntry(
            d_row, placeholder_text="پوشه مقصد استخراج",
            font=get_font(15), justify="right")
        self.extract_output_entry.pack(side="right", fill="x", expand=True, padx=6)

        p_row = ctk.CTkFrame(tab, fg_color="transparent")
        p_row.grid(row=4, column=0, sticky="ew", padx=12, pady=8)
        ctk.CTkLabel(p_row, text="رمز عبور:", width=230,
                     font=get_font(16), anchor="e").pack(side="right")
        self.extract_show_pwd = ctk.CTkCheckBox(
            p_row, text="نمایش", font=get_font(15),
            command=self.toggle_extract_pwd)
        self.extract_show_pwd.pack(side="right", padx=6)
        self.extract_password_entry = ctk.CTkEntry(
            p_row, placeholder_text="در صورت رمزدار بودن",
            show="•", font=get_font(15), justify="right")
        self.extract_password_entry.pack(side="right", fill="x", expand=True, padx=6)

        self.extract_btn = ctk.CTkButton(
            tab, text="🔓 رمزگشایی و استخراج", height=52,
            font=get_font(19, "bold"), command=self.run_extract)
        self.extract_btn.grid(row=5, column=0, sticky="ew", padx=12, pady=(18, 6))

        self.extract_progress = self.make_progress_bar(tab)
        self.extract_progress.grid(row=6, column=0, sticky="ew", padx=12, pady=6)

        self.extract_files = []

    def toggle_extract_pwd(self):
        self.extract_password_entry.configure(
            show="" if self.extract_show_pwd.get() else "•")

    def pick_qzx_for_extract(self):
        files = filedialog.askopenfilenames(
            title="انتخاب فایل‌های .qzx",
            filetypes=[("QZX Archive", "*.qzx"), ("All Files", "*.*")])
        if files:
            self.extract_files.extend([f for f in files if f not in self.extract_files])
            self.refresh_extract_list()

    def clear_extract_list(self):
        self.extract_files = []
        self.refresh_extract_list()

    def refresh_extract_list(self):
        self.extract_files_list.delete("1.0", "end")
        for f in self.extract_files:
            self.extract_files_list.insert("end", f + "\n")

    def pick_output_dir_for_extract(self):
        d = filedialog.askdirectory(title="انتخاب پوشه خروجی")
        if d:
            self.extract_output_entry.delete(0, "end")
            self.extract_output_entry.insert(0, d)

    def run_extract(self):
        if not self.extract_files:
            messagebox.showwarning("توجه", "حداقل یک فایل .qzx انتخاب کنید.")
            return
        out_dir = self.extract_output_entry.get().strip()
        if not out_dir:
            messagebox.showwarning("توجه", "پوشه خروجی را مشخص کنید.")
            return
        pwd = self.extract_password_entry.get().strip() or None
        self.extract_btn.configure(state="disabled", text="در حال استخراج...")
        threading.Thread(
            target=self._do_extract, args=(list(self.extract_files), out_dir, pwd),
            daemon=True).start()

    def _do_extract(self, files, out_dir, pwd):
        try:
            total = len(files)
            for idx, qzx in enumerate(files):
                def cb(frac, msg, idx=idx):
                    self.extract_progress.set((idx + frac) / total)
                    self.set_status(msg)
                extract_qzx(qzx, out_dir, pwd, progress_cb=cb)
            self.after(0, lambda: self._extract_done(out_dir))
        except Exception as e:
            self.after(0, lambda: self._extract_error(e))

    def _extract_done(self, out_dir):
        self.extract_btn.configure(state="normal", text="🔓 رمزگشایی و استخراج")
        self.extract_progress.set(1)
        self.set_status(f"✅ استخراج شد در: {out_dir}")
        messagebox.showinfo("موفق", f"فایل‌ها استخراج شدند:\n{out_dir}")

    def _extract_error(self, e):
        self.extract_btn.configure(state="normal", text="🔓 رمزگشایی و استخراج")
        self.extract_progress.set(0)
        self.set_status("❌ خطا در استخراج")
        messagebox.showerror("خطا", f"استخراج ناموفق بود:\n{e}")

    # ========================================================
    # تب ۳: نمایش محتویات
    # ========================================================
    def build_preview_tab(self):
        tab = self.tab_preview
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(4, weight=1)

        ctk.CTkLabel(tab, text="فایل .qzx را انتخاب کنید تا محتویاتش نمایش داده شود",
                     font=get_font(18, "bold"), anchor="e").grid(
            row=0, column=0, sticky="ew", padx=12, pady=(14, 8))

        top = ctk.CTkFrame(tab, fg_color="transparent")
        top.grid(row=1, column=0, sticky="ew", padx=12, pady=6)

        ctk.CTkButton(top, text="📂 انتخاب فایل .qzx", font=get_font(16),
                      command=self.pick_qzx_for_preview).pack(side="right", padx=4)
        ctk.CTkButton(top, text="🔍 نمایش محتویات", font=get_font(16),
                      fg_color="gray40", hover_color="gray30",
                      command=self.run_preview).pack(side="right", padx=4)

        self.preview_path_entry = ctk.CTkEntry(
            top, placeholder_text="مسیر فایل .qzx",
            font=get_font(15), justify="right")
        self.preview_path_entry.pack(side="right", fill="x", expand=True, padx=6)

        p_row = ctk.CTkFrame(tab, fg_color="transparent")
        p_row.grid(row=2, column=0, sticky="ew", padx=12, pady=(4, 8))
        ctk.CTkLabel(p_row, text="رمز عبور (اختیاری):", width=230,
                     font=get_font(16), anchor="e").pack(side="right")
        self.preview_password_entry = ctk.CTkEntry(
            p_row, placeholder_text="در صورت رمزدار بودن", show="•",
            font=get_font(15), justify="right")
        self.preview_password_entry.pack(side="right", fill="x", expand=True, padx=6)

        ctk.CTkLabel(tab, text="محتوای آرشیو", font=get_font(16, "bold"),
                     anchor="e").grid(row=3, column=0, sticky="ew",
                                      padx=12, pady=(6, 2))

        # ❗ همه پارامترهای لیبل صریح پاس داده می‌شوند
        list_frame = ctk.CTkScrollableFrame(
            tab,
            label_text="",
            label_font=get_font(14),
            label_text_color=("gray14", "gray84"),
            label_fg_color=("gray90", "gray18"),
        )
        list_frame.grid(row=4, column=0, sticky="nsew", padx=12, pady=8)
        self.preview_list_frame = list_frame
        self.preview_rows = []

        self.preview_info = ctk.CTkLabel(
            tab, text="هنوز فایلی بارگذاری نشده",
            font=get_font(14), anchor="e")
        self.preview_info.grid(row=5, column=0, sticky="ew", padx=12, pady=6)

    def pick_qzx_for_preview(self):
        path = filedialog.askopenfilename(
            title="انتخاب فایل .qzx",
            filetypes=[("QZX Archive", "*.qzx"), ("All Files", "*.*")])
        if path:
            self.preview_path_entry.delete(0, "end")
            self.preview_path_entry.insert(0, path)
            self.run_preview()

    def run_preview(self):
        path = self.preview_path_entry.get().strip()
        if not path or not os.path.isfile(path):
            messagebox.showwarning("توجه", "فایل .qzx معتبر انتخاب کنید.")
            return
        pwd = self.preview_password_entry.get().strip() or None
        self.preview_info.configure(text="در حال خواندن...")
        threading.Thread(
            target=self._do_preview, args=(path, pwd), daemon=True).start()

    def _do_preview(self, path, pwd):
        try:
            data = list_qzx_contents(path, pwd)
            self.after(0, lambda: self._render_preview(data, path))
        except Exception as e:
            self.after(0, lambda: messagebox.showerror(
                "خطا", f"خواندن فایل ناموفق بود (شاید رمز اشتباه است):\n{e}"))

    def _render_preview(self, data, path):
        # پاک کردن ردیف‌های قبلی
        for row in self.preview_rows:
            try:
                row.destroy()
            except Exception:
                pass
        self.preview_rows.clear()

        total_size = sum(d["size"] for d in data)
        self.preview_info.configure(
            text=f"{len(data)} فایل — مجموع {human_size(total_size)} — {os.path.basename(path)}")

        for d in data:
            row = ctk.CTkFrame(self.preview_list_frame, corner_radius=8,
                               fg_color=("gray85", "gray20"))
            row.pack(fill="x", pady=4, padx=4)
            self.preview_rows.append(row)

            icon = "🔒" if d["encrypted"] else "📄"
            name_label = ctk.CTkLabel(
                row, text=f"{icon}  {d['name']}",
                font=get_font(15, "bold"), anchor="e")
            name_label.pack(fill="x", padx=10, pady=(6, 2))

            size_label = ctk.CTkLabel(
                row, text=f"{human_size(d['size'])} → {human_size(d['compressed'])}",
                font=get_font(13), anchor="e", text_color=("gray40", "gray70"))
            size_label.pack(fill="x", padx=10, pady=(0, 6))

            open_btn = ctk.CTkButton(
                row, text="باز کردن", width=100, font=get_font(14),
                command=lambda n=d["name"], p=path: self.open_member(p, n))
            open_btn.pack(anchor="e", padx=10, pady=(0, 8))

            for widget in (row, name_label, size_label):
                widget.bind("<Double-Button-1>",
                            lambda e, n=d["name"], p=path: self.open_member(p, n))

        self.set_status(f"✅ {len(data)} فایل در آرشیو")

    def open_member(self, qzx_path, member_name):
        pwd = self.preview_password_entry.get().strip() or None
        try:
            with pyzipper.AESZipFile(qzx_path, 'r') as zf:
                if pwd:
                    zf.setpassword(pwd.encode('utf-8'))
                data = zf.read(member_name)
            tmp_dir = os.path.join(tempfile.gettempdir(), "WinQZX_preview")
            os.makedirs(tmp_dir, exist_ok=True)
            safe_name = os.path.basename(member_name) or "file"
            out_path = os.path.join(tmp_dir, safe_name)
            base, ext = os.path.splitext(out_path)
            counter = 1
            while os.path.exists(out_path):
                out_path = f"{base}_{counter}{ext}"
                counter += 1
            with open(out_path, 'wb') as f:
                f.write(data)
            open_file_os(out_path)
            self.set_status(f"📂 باز شد: {safe_name}")
        except Exception as e:
            messagebox.showerror("خطا", f"باز کردن فایل ناموفق بود:\n{e}")

    # ========================================================
    # تب ۴: رمزنگاری فایل
    # ========================================================
    def build_encrypt_tab(self):
        tab = self.tab_encrypt
        tab.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(tab, text="فایل‌ها را برای رمزنگاری/رمزگشایی سریع انتخاب کنید",
                     font=get_font(18, "bold"), anchor="e").grid(
            row=0, column=0, sticky="ew", padx=12, pady=(14, 8))

        self.enc_files_list = ctk.CTkTextbox(tab, height=170, font=get_font(15))
        self.enc_files_list.grid(row=1, column=0, sticky="ew", padx=12)

        btn_row = ctk.CTkFrame(tab, fg_color="transparent")
        btn_row.grid(row=2, column=0, sticky="ew", padx=12, pady=10)
        ctk.CTkButton(btn_row, text="➕ افزودن فایل‌ها", font=get_font(16),
                      command=self.pick_enc_inputs).pack(side="right", padx=4)
        ctk.CTkButton(btn_row, text="🗑 پاک کردن لیست", font=get_font(16),
                      fg_color="gray40", hover_color="gray30",
                      command=self.clear_enc_list).pack(side="right", padx=4)

        o_row = ctk.CTkFrame(tab, fg_color="transparent")
        o_row.grid(row=3, column=0, sticky="ew", padx=12, pady=8)
        ctk.CTkLabel(o_row, text="پوشه خروجی:", width=230,
                     font=get_font(16), anchor="e").pack(side="right")
        ctk.CTkButton(o_row, text="انتخاب", width=90, font=get_font(15),
                      command=self.pick_enc_output_dir).pack(side="right", padx=4)
        self.enc_output_entry = ctk.CTkEntry(
            o_row, placeholder_text="پوشه خروجی",
            font=get_font(15), justify="right")
        self.enc_output_entry.pack(side="right", fill="x", expand=True, padx=6)

        p_row = ctk.CTkFrame(tab, fg_color="transparent")
        p_row.grid(row=4, column=0, sticky="ew", padx=12, pady=8)
        ctk.CTkLabel(p_row, text="رمز عبور:", width=230,
                     font=get_font(16), anchor="e").pack(side="right")
        self.enc_show_pwd = ctk.CTkCheckBox(
            p_row, text="نمایش", font=get_font(15),
            command=self.toggle_enc_pwd)
        self.enc_show_pwd.pack(side="right", padx=6)
        self.enc_password_entry = ctk.CTkEntry(
            p_row, placeholder_text="رمز", show="•",
            font=get_font(15), justify="right")
        self.enc_password_entry.pack(side="right", fill="x", expand=True, padx=6)

        b_row = ctk.CTkFrame(tab, fg_color="transparent")
        b_row.grid(row=5, column=0, sticky="ew", padx=12, pady=(18, 6))
        self.enc_btn = ctk.CTkButton(
            b_row, text="🔒 رمزنگاری همه", height=52,
            font=get_font(18, "bold"), command=self.run_encrypt)
        self.enc_btn.pack(side="right", fill="x", expand=True, padx=4)
        self.dec_btn = ctk.CTkButton(
            b_row, text="🔓 رمزگشایی همه", height=52,
            font=get_font(18, "bold"),
            fg_color="gray40", hover_color="gray30",
            command=self.run_decrypt)
        self.dec_btn.pack(side="right", fill="x", expand=True, padx=4)

        self.enc_progress = self.make_progress_bar(tab)
        self.enc_progress.grid(row=6, column=0, sticky="ew", padx=12, pady=6)

        self.enc_files = []

    def toggle_enc_pwd(self):
        self.enc_password_entry.configure(
            show="" if self.enc_show_pwd.get() else "•")

    def pick_enc_inputs(self):
        files = filedialog.askopenfilenames(title="انتخاب فایل‌ها")
        if files:
            self.enc_files.extend([f for f in files if f not in self.enc_files])
            self.refresh_enc_list()

    def clear_enc_list(self):
        self.enc_files = []
        self.refresh_enc_list()

    def refresh_enc_list(self):
        self.enc_files_list.delete("1.0", "end")
        for f in self.enc_files:
            self.enc_files_list.insert("end", f + "\n")

    def pick_enc_output_dir(self):
        d = filedialog.askdirectory(title="انتخاب پوشه خروجی")
        if d:
            self.enc_output_entry.delete(0, "end")
            self.enc_output_entry.insert(0, d)

    def _run_batch(self, mode):
        if not self.enc_files:
            messagebox.showwarning("توجه", "حداقل یک فایل انتخاب کنید.")
            return
        out_dir = self.enc_output_entry.get().strip()
        if not out_dir:
            messagebox.showwarning("توجه", "پوشه خروجی را مشخص کنید.")
            return
        pwd = self.enc_password_entry.get().strip()
        if not pwd:
            messagebox.showwarning("توجه", "رمز عبور را وارد کنید.")
            return
        btn = self.enc_btn if mode == "encrypt" else self.dec_btn
        btn.configure(state="disabled", text="...")
        threading.Thread(
            target=self._do_batch,
            args=(mode, list(self.enc_files), out_dir, pwd, btn),
            daemon=True).start()

    def run_encrypt(self):
        self._run_batch("encrypt")

    def run_decrypt(self):
        self._run_batch("decrypt")

    def _do_batch(self, mode, files, out_dir, pwd, btn):
        total = len(files)
        try:
            for idx, src in enumerate(files):
                base = os.path.basename(src)
                if mode == "encrypt":
                    dst = os.path.join(out_dir, base + ".qzxe")
                    self.set_status(f"رمزنگاری: {base}")
                    with pyzipper.AESZipFile(
                        dst, 'w', compression=pyzipper.ZIP_LZMA,
                        encryption=pyzipper.WZ_AES,
                    ) as zf:
                        zf.setpassword(pwd.encode('utf-8'))
                        zf.write(src, base)
                else:
                    out_name = base[:-5] if base.lower().endswith(".qzxe") else base + ".dec"
                    dst = os.path.join(out_dir, out_name)
                    self.set_status(f"رمزگشایی: {base}")
                    with pyzipper.AESZipFile(src, 'r') as zf:
                        zf.setpassword(pwd.encode('utf-8'))
                        names = zf.namelist()
                        if not names:
                            raise ValueError("فایل خالی است")
                        data = zf.read(names[0])
                    with open(dst, 'wb') as f:
                        f.write(data)
                self.enc_progress.set((idx + 1) / total)
            self.after(0, lambda: self._batch_done(mode, out_dir, btn))
        except Exception as e:
            self.after(0, lambda: self._batch_error(mode, e, btn))

    def _batch_done(self, mode, out_dir, btn):
        btn.configure(
            state="normal",
            text="🔒 رمزنگاری همه" if mode == "encrypt" else "🔓 رمزگشایی همه")
        self.enc_progress.set(1)
        label = "رمزنگاری" if mode == "encrypt" else "رمزگشایی"
        self.set_status(f"✅ {label} شد در: {out_dir}")
        messagebox.showinfo("موفق", f"{label} همه فایل‌ها انجام شد:\n{out_dir}")

    def _batch_error(self, mode, e, btn):
        btn.configure(
            state="normal",
            text="🔒 رمزنگاری همه" if mode == "encrypt" else "🔓 رمزگشایی همه")
        self.enc_progress.set(0)
        label = "رمزنگاری" if mode == "encrypt" else "رمزگشایی"
        self.set_status(f"❌ خطا در {label}")
        messagebox.showerror("خطا", f"{label} ناموفق بود:\n{e}")


# ============================================================
if __name__ == "__main__":
    app = WinQZXApp()
    app.mainloop()