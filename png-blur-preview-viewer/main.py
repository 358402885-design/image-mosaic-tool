import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageFilter, ImageEnhance, ImageTk, ImageChops

APP_TITLE = "幻影坦克 · 单图静态 PNG"
MAX_PREVIEW = (430, 430)

class App:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("1040x720")
        self.root.minsize(820, 600)
        self.source = None
        self.original = None
        self.preview_refs = []
        self._ui()

    def _ui(self):
        top = ttk.Frame(self.root, padding=12)
        top.pack(fill="x")
        ttk.Button(top, text="导入一张清晰图片", command=self.open_image).pack(side="left")
        self.file_label = ttk.Label(top, text="尚未选择图片")
        self.file_label.pack(side="left", padx=12)

        info = ttk.Label(self.root,
            text="单图静态 PNG：缩小时自然损失细节，原尺寸保留清晰细节。不会使用 APNG 动画。",
            padding=(12, 0), foreground="#245b86")
        info.pack(anchor="w")

        controls = ttk.Frame(self.root, padding=12)
        controls.pack(fill="x")
        ttk.Label(controls, text="细节增强").pack(side="left")
        self.detail_var = tk.DoubleVar(value=1.35)
        ttk.Scale(controls, from_=1.0, to=2.8, variable=self.detail_var,
                  command=self.refresh_preview).pack(side="left", fill="x", expand=True, padx=10)
        self.detail_value = ttk.Label(controls, text="1.35")
        self.detail_value.pack(side="left")
        ttk.Label(controls, text="输出尺寸").pack(side="left", padx=(24, 6))
        self.size_var = tk.StringVar(value="保持原图尺寸")
        ttk.Combobox(controls, textvariable=self.size_var, state="readonly", width=16,
                     values=("保持原图尺寸", "长边 2048 像素", "长边 3000 像素", "长边 4096 像素")).pack(side="left")

        previews = ttk.Frame(self.root, padding=12)
        previews.pack(fill="both", expand=True)
        self.left = ttk.LabelFrame(previews, text="缩略图预览（模拟小尺寸显示）", padding=8)
        self.left.pack(side="left", fill="both", expand=True, padx=(0, 6))
        self.right = ttk.LabelFrame(previews, text="原尺寸清晰预览", padding=8)
        self.right.pack(side="left", fill="both", expand=True, padx=(6, 0))
        self.thumb_preview = ttk.Label(self.left, text="导入图片后显示", anchor="center")
        self.thumb_preview.pack(fill="both", expand=True)
        self.full_preview = ttk.Label(self.right, text="导入图片后显示", anchor="center")
        self.full_preview.pack(fill="both", expand=True)

        bottom = ttk.Frame(self.root, padding=12)
        bottom.pack(fill="x")
        ttk.Button(bottom, text="生成静态 PNG", command=self.save_png).pack(side="left")
        self.status = ttk.Label(bottom, text="等待导入图片")
        self.status.pack(side="left", padx=12)

        note = ("说明：PNG 是静态像素文件，双击不会触发换画面；单张输入图也不能凭空显示另一张隐藏图。"
                "本工具输出普通 PNG，缩略图和原图的差异来自显示尺寸与缩放。")
        ttk.Label(self.root, text=note, padding=(12, 0, 12, 12), wraplength=980,
                  foreground="#666").pack(anchor="w")

    def open_image(self):
        path = filedialog.askopenfilename(
            title="选择清晰原图",
            filetypes=[("图片文件", "*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff"), ("所有文件", "*.*")]
        )
        if not path:
            return
        try:
            with Image.open(path) as im:
                im.load()
                self.original = im.convert("RGB")
            self.source = path
            self.file_label.config(text=os.path.basename(path))
            self.refresh_preview()
            self.status.config(text=f"原图：{self.original.width} × {self.original.height}")
        except Exception as exc:
            messagebox.showerror("导入失败", str(exc))

    def make_output(self):
        if self.original is None:
            return None
        base = self.original
        choice = self.size_var.get()
        limits = {"长边 2048 像素": 2048, "长边 3000 像素": 3000, "长边 4096 像素": 4096}
        if choice in limits:
            limit = limits[choice]
            if max(base.size) > limit:
                ratio = limit / max(base.size)
                base = base.resize((round(base.width * ratio), round(base.height * ratio)), Image.Resampling.LANCZOS)
        amount = float(self.detail_var.get())
        if amount <= 1.001:
            return base.copy()
        soft = base.filter(ImageFilter.GaussianBlur(radius=1.15))
        high = ImageChops.subtract(base, soft, scale=1.0, offset=128)
        # Add a controlled high-frequency detail layer while keeping natural colors.
        enhanced = ImageChops.add(base, ImageChops.subtract(high, Image.new("RGB", base.size, (128,128,128))),
                                  scale=1.0 / amount, offset=0)
        return ImageEnhance.Sharpness(enhanced).enhance(1.05)

    def refresh_preview(self, *_):
        self.detail_value.config(text=f"{self.detail_var.get():.2f}")
        if self.original is None:
            return
        try:
            out = self.make_output()
            thumb = out.copy()
            thumb.thumbnail((220, 220), Image.Resampling.BILINEAR)
            self._show_preview(thumb, self.thumb_preview, MAX_PREVIEW)
            self._show_preview(out, self.full_preview, MAX_PREVIEW)
        except Exception as exc:
            self.status.config(text=f"预览错误：{exc}")

    def _show_preview(self, im, widget, bounds):
        copy = im.copy()
        copy.thumbnail(bounds, Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(copy)
        widget.configure(image=photo, text="")
        widget.image = photo
        self.preview_refs.append(photo)
        self.preview_refs = self.preview_refs[-4:]

    def save_png(self):
        if self.original is None:
            messagebox.showwarning("尚未导入图片", "请先导入一张清晰图片。")
            return
        stem = os.path.splitext(os.path.basename(self.source))[0]
        path = filedialog.asksaveasfilename(
            title="保存静态 PNG", initialfile=stem + "_幻影坦克.png",
            defaultextension=".png", filetypes=[("PNG 图片", "*.png")]
        )
        if not path:
            return
        try:
            result = self.make_output()
            result.save(path, format="PNG", optimize=True)
            with Image.open(path) as check:
                check.load()
                if check.format != "PNG" or check.size != result.size or getattr(check, "is_animated", False):
                    raise RuntimeError("导出校验失败：文件不是预期的静态 PNG。")
            self.status.config(text=f"已生成：{path}")
            messagebox.showinfo("生成成功", f"已保存普通静态 PNG。\n尺寸：{result.width} × {result.height}\n文件：{path}")
        except Exception as exc:
            messagebox.showerror("生成失败", str(exc))

if __name__ == "__main__":
    root = tk.Tk()
    try:
        ttk.Style().theme_use("vista")
    except Exception:
        pass
    App(root)
    root.mainloop()
