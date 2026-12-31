import os
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageFilter, ImageTk

APP_TITLE = "PNG 模糊预览 · 点击查看高清原图"
PREVIEW_DIR = "_模糊预览"

class App:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("1120x760")
        self.root.minsize(820, 560)
        self.folder = ""
        self.files = []
        self.photos = []
        self.current = None
        self._build()

    def _build(self):
        bar = ttk.Frame(self.root, padding=10)
        bar.pack(fill="x")
        ttk.Button(bar, text="选择 PNG 文件夹", command=self.choose_folder).pack(side="left")
        self.path_label = ttk.Label(bar, text="尚未选择文件夹", foreground="#555")
        self.path_label.pack(side="left", padx=12)
        self.status = ttk.Label(self.root, text="选择文件夹后，软件会批量生成模糊预览；原图不会被修改。", padding=(10, 0))
        self.status.pack(fill="x")

        body = ttk.Panedwindow(self.root, orient="horizontal")
        body.pack(fill="both", expand=True, padx=10, pady=10)
        left = ttk.Frame(body, width=330)
        right = ttk.Frame(body)
        body.add(left, weight=1)
        body.add(right, weight=4)

        ttk.Label(left, text="模糊预览列表（点击查看清晰原图）").pack(anchor="w", pady=(0,6))
        self.canvas = tk.Canvas(left, highlightthickness=0)
        scroll = ttk.Scrollbar(left, orient="vertical", command=self.canvas.yview)
        self.list_frame = ttk.Frame(self.canvas)
        self.list_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.create_window((0,0), window=self.list_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scroll.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        self.image_label = ttk.Label(right, text="点击左侧任意模糊预览，\n这里显示清晰原图", anchor="center")
        self.image_label.pack(fill="both", expand=True)
        self.name_label = ttk.Label(right, text="", padding=8)
        self.name_label.pack(fill="x")

    def choose_folder(self):
        folder = filedialog.askdirectory(title="选择包含 PNG 图片的文件夹")
        if not folder:
            return
        self.folder = folder
        self.path_label.config(text=folder)
        self.status.config(text="正在扫描 PNG 并生成模糊预览…")
        for w in self.list_frame.winfo_children():
            w.destroy()
        self.photos.clear()
        self.files.clear()
        self.current = None
        threading.Thread(target=self._scan_and_make, daemon=True).start()

    def _scan_and_make(self):
        found = []
        for name in sorted(os.listdir(self.folder), key=str.lower):
            path = os.path.join(self.folder, name)
            if os.path.isfile(path) and name.lower().endswith(".png"):
                found.append(path)
        out_dir = os.path.join(self.folder, PREVIEW_DIR)
        os.makedirs(out_dir, exist_ok=True)
        made = 0
        for path in found:
            try:
                with Image.open(path) as im:
                    im.load()
                    thumb = im.convert("RGBA")
                    thumb.thumbnail((220, 150), Image.Resampling.LANCZOS)
                    blurred = thumb.filter(ImageFilter.GaussianBlur(radius=max(3, min(12, min(thumb.size)/18))))
                    dest = os.path.join(out_dir, os.path.basename(path))
                    blurred.save(dest, format="PNG")
                    made += 1
            except Exception:
                pass
        self.root.after(0, lambda: self._populate(found, made, out_dir))

    def _populate(self, found, made, out_dir):
        self.files = found
        for i, path in enumerate(found):
            try:
                with Image.open(os.path.join(out_dir, os.path.basename(path))) as im:
                    im.thumbnail((110, 78), Image.Resampling.LANCZOS)
                    photo = ImageTk.PhotoImage(im.copy())
                self.photos.append(photo)
                row = ttk.Frame(self.list_frame, padding=4)
                row.pack(fill="x", anchor="w")
                img = ttk.Label(row, image=photo, cursor="hand2")
                img.pack(side="left")
                lbl = ttk.Label(row, text=os.path.basename(path), wraplength=175, cursor="hand2")
                lbl.pack(side="left", padx=8)
                for widget in (row, img, lbl):
                    widget.bind("<Button-1>", lambda e, p=path: self.show_clear(p))
            except Exception:
                continue
        self.status.config(text=f"完成：找到 {len(found)} 张 PNG，已生成 {made} 张模糊预览。原图未修改。")
        if not found:
            messagebox.showinfo("没有找到 PNG", "所选文件夹内没有 PNG 图片。")

    def show_clear(self, path):
        try:
            with Image.open(path) as im:
                im.load()
                image = im.convert("RGBA")
            self.root.update_idletasks()
            max_w = max(300, self.image_label.winfo_width()-30)
            max_h = max(250, self.image_label.winfo_height()-30)
            image.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(image)
            self.image_label.configure(image=photo, text="")
            self.image_label.image = photo
            self.name_label.configure(text=f"清晰原图：{os.path.basename(path)}")
            self.current = path
        except Exception as e:
            messagebox.showerror("打开失败", f"无法读取图片：\n{e}")

if __name__ == "__main__":
    root = tk.Tk()
    try:
        ttk.Style().theme_use("vista")
    except Exception:
        pass
    App(root)
    root.mainloop()
