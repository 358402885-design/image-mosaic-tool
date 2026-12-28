import io
import os
import zipfile
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk, ImageDraw

class MosaicApp:
    def __init__(self, root):
        self.root = root
        self.root.title("批量图片马赛克工具")
        self.root.geometry("1280x820")
        self.root.minsize(980, 650)
        self.paths, self.images, self.masks = [], [], []
        self.index = 0
        self.tool = tk.StringVar(value="brush")
        self.brush_size = tk.IntVar(value=36)
        self.pixel_size = tk.IntVar(value=14)
        self.apply_mode = tk.StringVar(value="individual")
        self.zoom = 1.0
        self.fit_scale = self.scale = 1.0
        self.offset_x = self.offset_y = 0
        self.preview = self.overlay_preview = self.thumb_preview = None
        self.dragging = False
        self.last_point = self.rect_start = self.rect_item = None
        self.undo_stack = []
        self._build_ui()
        self._bind_canvas()

    def _build_ui(self):
        top = ttk.Frame(self.root, padding=8); top.pack(fill="x")
        ttk.Button(top, text="导入图片（可多选）", command=self.load_images).pack(side="left")
        ttk.Button(top, text="导出全部图片", command=self.export_all).pack(side="left", padx=5)
        ttk.Button(top, text="撤销", command=self.undo).pack(side="left", padx=5)
        ttk.Button(top, text="当前选区复制到全部", command=self.copy_selection_to_all).pack(side="left", padx=5)
        ttk.Button(top, text="第一张选区同步到全部", command=self.copy_first_selection_to_all).pack(side="left", padx=5)
        ttk.Button(top, text="清除当前选区", command=self.clear_current).pack(side="left", padx=5)
        ttk.Button(top, text="清除全部选区", command=self.clear_all).pack(side="left", padx=5)
        body = ttk.Frame(self.root, padding=(8, 0, 8, 8)); body.pack(fill="both", expand=True)
        left = ttk.Frame(body, width=245); left.pack(side="left", fill="y", padx=(0, 8)); left.pack_propagate(False)
        ttk.Label(left, text="图片列表", font=("Segoe UI", 11, "bold")).pack(anchor="w")
        self.thumb_label = ttk.Label(left, text="暂无预览", anchor="center", relief="groove")
        self.thumb_label.pack(fill="x", pady=(6, 5), ipady=5)
        list_frame = ttk.Frame(left); list_frame.pack(fill="both", expand=True)
        self.listbox = tk.Listbox(list_frame, activestyle="dotbox", font=("Segoe UI", 9), exportselection=False)
        sb = ttk.Scrollbar(list_frame, orient="vertical", command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=sb.set); self.listbox.pack(side="left", fill="both", expand=True); sb.pack(side="right", fill="y")
        self.listbox.bind("<<ListboxSelect>>", self.on_select)
        ttk.Label(left, text="批量涂选方式", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(10, 3))
        ttk.Radiobutton(left, text="每张图片单独涂选", variable=self.apply_mode, value="individual", command=self.render).pack(anchor="w")
        ttk.Radiobutton(left, text="第一张选区应用到全部", variable=self.apply_mode, value="first", command=self.render).pack(anchor="w")
        ttk.Separator(left).pack(fill="x", pady=9)
        ttk.Label(left, text="涂选工具", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        ttk.Radiobutton(left, text="画笔涂抹", variable=self.tool, value="brush").pack(anchor="w")
        ttk.Radiobutton(left, text="矩形选区", variable=self.tool, value="rect").pack(anchor="w")
        ttk.Radiobutton(left, text="橡皮擦（擦除选区）", variable=self.tool, value="eraser").pack(anchor="w")
        ttk.Label(left, text="画笔 / 橡皮擦大小").pack(anchor="w", pady=(8, 0))
        ttk.Scale(left, from_=4, to=180, variable=self.brush_size, orient="horizontal").pack(fill="x")
        self.brush_label = ttk.Label(left, text="36 px"); self.brush_label.pack(anchor="e")
        self.brush_size.trace_add("write", lambda *_: self.brush_label.config(text=f"{self.brush_size.get()} px"))
        ttk.Label(left, text="马赛克颗粒大小").pack(anchor="w", pady=(8, 0))
        ttk.Scale(left, from_=3, to=64, variable=self.pixel_size, orient="horizontal").pack(fill="x")
        self.pixel_label = ttk.Label(left, text="14 px"); self.pixel_label.pack(anchor="e")
        self.pixel_size.trace_add("write", lambda *_: self.pixel_label.config(text=f"{self.pixel_size.get()} px"))
        ttk.Separator(left).pack(fill="x", pady=9)
        ttk.Label(left, text="快捷操作", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        zoom_row = ttk.Frame(left); zoom_row.pack(fill="x", pady=4)
        ttk.Button(zoom_row, text="－", width=4, command=lambda: self.change_zoom(0.8)).pack(side="left")
        ttk.Button(zoom_row, text="适应窗口", command=self.fit_image).pack(side="left", padx=4, expand=True, fill="x")
        ttk.Button(zoom_row, text="＋", width=4, command=lambda: self.change_zoom(1.25)).pack(side="left")
        self.zoom_label = ttk.Label(left, text="缩放：100%"); self.zoom_label.pack(anchor="e")
        ttk.Label(left, text="提示：鼠标左键拖动涂选；滚轮缩放；复制选区可将当前选区同步到所有图片。", wraplength=225).pack(anchor="w", pady=(8, 0))
        right = ttk.Frame(body); right.pack(side="left", fill="both", expand=True)
        self.status = ttk.Label(right, text="请先导入图片", anchor="w"); self.status.pack(fill="x", pady=(0, 6))
        self.canvas = tk.Canvas(right, bg="#252525", highlightthickness=0, cursor="crosshair"); self.canvas.pack(fill="both", expand=True)
        nav = ttk.Frame(right); nav.pack(fill="x", pady=(6, 0))
        ttk.Button(nav, text="上一张", command=lambda: self.change_image(-1)).pack(side="left")
        ttk.Button(nav, text="下一张", command=lambda: self.change_image(1)).pack(side="left", padx=5)
        self.counter = ttk.Label(nav, text="0 / 0"); self.counter.pack(side="left", padx=8)
        ttk.Label(nav, text="导出保留原图尺寸，不覆盖原文件。").pack(side="right")

    def _bind_canvas(self):
        self.canvas.bind("<Configure>", lambda _e: self.render())
        self.canvas.bind("<ButtonPress-1>", self.on_press); self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release); self.canvas.bind("<MouseWheel>", self.on_mousewheel)
        self.canvas.bind("<Button-4>", lambda _e: self.change_zoom(1.1)); self.canvas.bind("<Button-5>", lambda _e: self.change_zoom(0.9))

    def load_images(self):
        paths = filedialog.askopenfilenames(title="选择图片", filetypes=[("图片文件", "*.png *.jpg *.jpeg *.bmp *.tif *.tiff *.webp"), ("所有文件", "*.*")])
        if not paths: return
        added = 0
        for path in paths:
            try:
                im = Image.open(path).convert("RGB")
                self.paths.append(path); self.images.append(im); self.masks.append(Image.new("L", im.size, 0))
                self.listbox.insert("end", os.path.basename(path)); added += 1
            except Exception as exc:
                messagebox.showwarning("无法读取", f"{os.path.basename(path)}\n{exc}")
        if added:
            self.index = len(self.images) - added
            self.listbox.selection_clear(0, "end"); self.listbox.selection_set(self.index); self.listbox.see(self.index); self.fit_image()
        self._update_status()

    def _update_status(self):
        total = len(self.images); self.counter.config(text=f"{self.index + 1 if total else 0} / {total}")
        if total:
            im = self.images[self.index]
            self.status.config(text=f"{os.path.basename(self.paths[self.index])}    |    {im.width} × {im.height}")
            thumb = im.copy(); thumb.thumbnail((220, 135), Image.Resampling.LANCZOS)
            self.thumb_preview = ImageTk.PhotoImage(thumb); self.thumb_label.configure(image=self.thumb_preview, text="")
        else:
            self.status.config(text="请先导入图片"); self.thumb_label.configure(image="", text="暂无预览")

    def on_select(self, _event=None):
        sel = self.listbox.curselection()
        if sel:
            self.index = sel[0]; self.undo_stack.clear(); self.fit_image(); self._update_status()

    def change_image(self, step):
        if not self.images: return
        self.index = max(0, min(len(self.images)-1, self.index + step))
        self.listbox.selection_clear(0, "end"); self.listbox.selection_set(self.index); self.listbox.see(self.index)
        self.undo_stack.clear(); self.fit_image(); self._update_status()

    def fit_image(self): self.zoom = 1.0; self.render()

    def change_zoom(self, factor):
        if not self.images: return
        self.zoom = max(0.15, min(6.0, self.zoom * factor)); self.render()

    def on_mousewheel(self, event): self.change_zoom(1.1 if event.delta > 0 else 0.9)
    def _mask_index(self): return 0 if self.apply_mode.get() == "first" else self.index

    def _mask_for_display(self):
        mask = self.masks[self._mask_index()]; im = self.images[self.index]
        return mask.resize(im.size, Image.Resampling.NEAREST) if mask.size != im.size else mask

    def _coords(self, event):
        im = self.images[self.index]
        x = (event.x - self.offset_x) / self.scale; y = (event.y - self.offset_y) / self.scale
        return max(0, min(im.width-1, int(x))), max(0, min(im.height-1, int(y)))

    def _to_mask_coords(self, p):
        im = self.images[self.index]; mask = self.masks[self._mask_index()]
        return int(p[0] * mask.width / im.width), int(p[1] * mask.height / im.height)

    def _save_undo(self):
        mi = self._mask_index(); self.undo_stack.append((mi, self.masks[mi].copy()))
        if len(self.undo_stack) > 40: self.undo_stack.pop(0)

    def render(self):
        self.canvas.delete("all")
        if not self.images:
            self.canvas.create_text(max(1, self.canvas.winfo_width()/2), max(1, self.canvas.winfo_height()/2),
                text="导入图片后，在这里涂选需要马赛克的区域", fill="white", font=("Segoe UI", 16))
            self._update_status(); return
        im = self.images[self.index]; cw, ch = max(1, self.canvas.winfo_width()), max(1, self.canvas.winfo_height())
        self.fit_scale = min((cw-24)/im.width, (ch-24)/im.height); self.scale = max(0.01, self.fit_scale * self.zoom)
        nw, nh = max(1, int(im.width*self.scale)), max(1, int(im.height*self.scale))
        self.offset_x, self.offset_y = (cw-nw)//2, (ch-nh)//2
        mask = self._mask_for_display(); block = max(2, int(self.pixel_size.get()))
        small = im.resize((max(1, im.width//block), max(1, im.height//block)), Image.Resampling.BILINEAR)
        mosaic = small.resize(im.size, Image.Resampling.NEAREST); display = im.copy(); display.paste(mosaic, (0, 0), mask)
        display = display.resize((nw, nh), Image.Resampling.LANCZOS)
        self.preview = ImageTk.PhotoImage(display); self.canvas.create_image(self.offset_x, self.offset_y, image=self.preview, anchor="nw")
        overlay = Image.new("RGBA", im.size, (255, 75, 25, 85)); overlay.putalpha(mask.point(lambda p: int(p * 0.34)))
        overlay = overlay.resize((nw, nh), Image.Resampling.NEAREST)
        self.overlay_preview = ImageTk.PhotoImage(overlay); self.canvas.create_image(self.offset_x, self.offset_y, image=self.overlay_preview, anchor="nw")
        self.zoom_label.config(text=f"缩放：{int(self.zoom*100)}%"); self._update_status()

    def on_press(self, event):
        if not self.images: return
        self._save_undo(); self.dragging = True; p = self._coords(event); self.last_point = p
        if self.tool.get() in ("brush", "eraser"): self._paint_line(p, p)
        else:
            self.rect_start = p
            if self.rect_item: self.canvas.delete(self.rect_item)
            self.rect_item = self.canvas.create_rectangle(event.x, event.y, event.x, event.y, outline="#ff572e", width=2, dash=(5, 3))

    def on_drag(self, event):
        if not self.dragging or not self.images: return
        p = self._coords(event)
        if self.tool.get() in ("brush", "eraser"): self._paint_line(self.last_point, p); self.last_point = p
        elif self.rect_start:
            x0 = self.offset_x + self.rect_start[0]*self.scale; y0 = self.offset_y + self.rect_start[1]*self.scale
            self.canvas.coords(self.rect_item, x0, y0, event.x, event.y)

    def on_release(self, event):
        if not self.dragging or not self.images: return
        if self.tool.get() == "rect" and self.rect_start:
            p1 = self._to_mask_coords(self.rect_start); p2 = self._to_mask_coords(self._coords(event))
            draw = ImageDraw.Draw(self.masks[self._mask_index()])
            draw.rectangle((min(p1[0],p2[0]), min(p1[1],p2[1]), max(p1[0],p2[0]), max(p1[1],p2[1])), fill=255)
        self.dragging = False; self.last_point = self.rect_start = None; self.render()

    def _paint_line(self, p0, p1):
        mask = self.masks[self._mask_index()]; a, b = self._to_mask_coords(p0), self._to_mask_coords(p1)
        im = self.images[self.index]; sx, sy = mask.width/im.width, mask.height/im.height
        radius = max(1, int(self.brush_size.get() * (sx+sy) / 4)); fill = 0 if self.tool.get() == "eraser" else 255
        draw = ImageDraw.Draw(mask); draw.line((a, b), fill=fill, width=radius*2)
        for x, y in (a, b): draw.ellipse((x-radius, y-radius, x+radius, y+radius), fill=fill)
        self.render()

    def undo(self):
        if self.undo_stack:
            mi, previous = self.undo_stack.pop(); self.masks[mi] = previous; self.render()

    def clear_current(self):
        if not self.images: return
        self._save_undo(); self.masks[self._mask_index()].paste(0, (0, 0, *self.masks[self._mask_index()].size)); self.render()

    def clear_all(self):
        if not self.images: return
        if messagebox.askyesno("确认", "确定清除所有图片的选区吗？"):
            self.masks = [Image.new("L", im.size, 0) for im in self.images]; self.undo_stack.clear(); self.render()

    def copy_selection_to_all(self):
        if not self.images: return
        source = self.masks[self._mask_index()].copy(); self._save_undo()
        for i, im in enumerate(self.images):
            self.masks[i] = source.copy() if source.size == im.size else source.resize(im.size, Image.Resampling.NEAREST)
        self.apply_mode.set("individual"); self.render()
        messagebox.showinfo("完成", "当前选区已按图片尺寸比例复制到全部图片。")

    def copy_first_selection_to_all(self):
        if not self.images: return
        source = self.masks[0].copy()
        for i, im in enumerate(self.images):
            self.masks[i] = source.copy() if source.size == im.size else source.resize(im.size, Image.Resampling.NEAREST)
        self.apply_mode.set("individual"); self.undo_stack.clear(); self.render()
        messagebox.showinfo("同步完成", "第一张图片的全部选区已同步到所有图片。\n现在处于“每张图片单独涂选”模式，可以逐张微调、增加或擦除区域。")

    def export_all(self):
        if not self.images:
            messagebox.showinfo("提示", "请先导入图片。"); return
        target = filedialog.asksaveasfilename(title="保存批量处理结果", defaultextension=".zip",
            initialfile="马赛克处理结果.zip", filetypes=[("ZIP 压缩包", "*.zip")])
        if not target: return
        try:
            with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as zf:
                for i, (path, im) in enumerate(zip(self.paths, self.images)):
                    mask = self.masks[0] if self.apply_mode.get() == "first" else self.masks[i]
                    if mask.size != im.size: mask = mask.resize(im.size, Image.Resampling.NEAREST)
                    block = max(2, int(self.pixel_size.get()))
                    small = im.resize((max(1, im.width//block), max(1, im.height//block)), Image.Resampling.BILINEAR)
                    mosaic = small.resize(im.size, Image.Resampling.NEAREST); result = im.copy(); result.paste(mosaic, (0, 0), mask)
                    ext = os.path.splitext(path)[1].lower(); fmt = "PNG" if ext == ".png" else "JPEG"
                    buf = io.BytesIO(); result.save(buf, format=fmt, quality=95)
                    stem = os.path.splitext(os.path.basename(path))[0]; out_ext = ".png" if fmt == "PNG" else ".jpg"
                    zf.writestr(f"{stem}_马赛克{out_ext}", buf.getvalue())
            messagebox.showinfo("导出完成", f"已导出 {len(self.images)} 张图片：\n{target}")
        except Exception as exc: messagebox.showerror("导出失败", str(exc))

if __name__ == "__main__":
    root = tk.Tk()
    try: ttk.Style().theme_use("vista")
    except tk.TclError: pass
    MosaicApp(root); root.mainloop()
