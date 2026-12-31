import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageFilter, ImageTk

APP_TITLE = "幻影坦克 APNG 生成器"

class App:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("980x680")
        self.root.minsize(780, 560)
        self.source = None
        self.original = None
        self.blurred = None
        self.preview_refs = []
        self._ui()

    def _ui(self):
        top = ttk.Frame(self.root, padding=12)
        top.pack(fill="x")
        ttk.Button(top, text="导入一张清晰图片", command=self.open_image).pack(side="left")
        self.file_label = ttk.Label(top, text="尚未选择图片")
        self.file_label.pack(side="left", padx=12)

        controls = ttk.Frame(self.root, padding=(12, 4))
        controls.pack(fill="x")
        ttk.Label(controls, text="模糊程度").pack(side="left")
        self.blur_var = tk.IntVar(value=10)
        ttk.Scale(controls, from_=2, to=30, variable=self.blur_var, command=self.refresh_preview).pack(side="left", fill="x", expand=True, padx=10)
        self.blur_value = ttk.Label(controls, text="10")
        self.blur_value.pack(side="left")
        ttk.Label(controls, text="模糊画面停留").pack(side="left", padx=(24, 4))
        self.delay_var = tk.IntVar(value=1200)
        ttk.Spinbox(controls, from_=300, to=5000, increment=100, textvariable=self.delay_var, width=8).pack(side="left")
        ttk.Label(controls, text="毫秒").pack(side="left", padx=4)

        previews = ttk.Frame(self.root, padding=12)
        previews.pack(fill="both", expand=True)
        self.left = ttk.LabelFrame(previews, text="第一帧：模糊预览", padding=8)
        self.left.pack(side="left", fill="both", expand=True, padx=(0, 6))
        self.right = ttk.LabelFrame(previews, text="第二帧：清晰原图", padding=8)
        self.right.pack(side="left", fill="both", expand=True, padx=(6, 0))
        self.blur_preview = ttk.Label(self.left, text="导入图片后显示", anchor="center")
        self.blur_preview.pack(fill="both", expand=True)
        self.clear_preview = ttk.Label(self.right, text="导入图片后显示", anchor="center")
        self.clear_preview.pack(fill="both", expand=True)

        bottom = ttk.Frame(self.root, padding=12)
        bottom.pack(fill="x")
        ttk.Button(bottom, text="生成动态 PNG（APNG）", command=self.save_apng).pack(side="left")
        self.status = ttk.Label(bottom, text="输出文件：先模糊显示，再切换为清晰画面。")
        self.status.pack(side="left", padx=12)

    def open_image(self):
        path = filedialog.askopenfilename(title="选择清晰原图", filetypes=[("图片文件", "*.png *.jpg *.jpeg *.webp *.bmp"), ("所有文件", "*.*")])
        if not path:
            return
        try:
            with Image.open(path) as im:
                im.load()
                self.original = im.convert("RGBA")
            self.source = path
            self.file_label.config(text=os.path.basename(path))
            self.refresh_preview()
        except Exception as exc:
            messagebox.showerror("导入失败", str(exc))

    def refresh_preview(self, *_):
        self.blur_value.config(text=str(self.blur_var.get()))
        if self.original is None:
            return
        self.blurred = self.original.filter(ImageFilter.GaussianBlur(radius=int(self.blur_var.get())))
        self._show_preview(self.blurred, self.blur_preview)
        self._show_preview(self.original, self.clear_preview)

    def _show_preview(self, im, widget):
        copy = im.copy()
        copy.thumbnail((430, 440), Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(copy)
        widget.configure(image=photo, text="")
        widget.image = photo
        self.preview_refs.append(photo)
        if len(self.preview_refs) > 4:
            self.preview_refs = self.preview_refs[-4:]

    def save_apng(self):
        if self.original is None:
            messagebox.showwarning("尚未导入图片", "请先导入一张清晰图片。")
            return
        default_name = os.path.splitext(os.path.basename(self.source))[0] + "_幻影坦克_APNG.png"
        path = filedialog.asksaveasfilename(title="保存动态 PNG", initialfile=default_name, defaultextension=".png", filetypes=[("PNG 图片", "*.png")])
        if not path:
            return
        try:
            blur_frame = self.original.filter(ImageFilter.GaussianBlur(radius=int(self.blur_var.get())))
            # Frame 1 is the blurred preview; frame 2 is the clear original.
            # APNG-capable viewers animate from the blurred first frame to the clear frame.
            blur_frame.save(
                path,
                format="PNG",
                save_all=True,
                append_images=[self.original],
                duration=[int(self.delay_var.get()), 60000],
                loop=1,
                disposal=[0, 0],
                blend=[0, 0],
                optimize=False
            )
            with Image.open(path) as check:
                if not getattr(check, "is_animated", False) or check.n_frames < 2:
                    raise RuntimeError("导出后检查失败：文件不是包含两帧的动态 PNG。")
            self.status.config(text="已生成双帧 APNG：" + path)
            messagebox.showinfo("生成成功", "已生成动态 PNG。支持 APNG 的查看器会先显示模糊帧，再显示清晰帧。Windows 自带照片查看器可能不播放 APNG；请先用支持 APNG 的查看器测试。")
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
