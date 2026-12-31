import base64, io, os, tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageFilter, ImageTk, PngImagePlugin

APP = "幻影坦克隐藏图生成器"

class App:
    def __init__(self, root):
        self.root=root; root.title(APP); root.geometry("1000x680"); root.minsize(800,520)
        self.files=[]; self.current=None; self.photo=None
        top=ttk.Frame(root,padding=12); top.pack(fill="x")
        ttk.Label(top,text=APP,font=("Microsoft YaHei UI",18,"bold")).pack(side="left")
        ttk.Button(top,text="选择单张图片",command=self.pick_one).pack(side="right",padx=4)
        ttk.Button(top,text="批量选择文件夹",command=self.pick_folder).pack(side="right",padx=4)
        body=ttk.Panedwindow(root,orient="horizontal"); body.pack(fill="both",expand=True,padx=12,pady=8)
        left=ttk.Frame(body); right=ttk.Frame(body); body.add(left,weight=1); body.add(right,weight=3)
        ttk.Label(left,text="待处理图片").pack(anchor="w")
        self.list=tk.Listbox(left,font=("Microsoft YaHei UI",10)); self.list.pack(fill="both",expand=True,pady=6); self.list.bind("<<ListboxSelect>>",self.select)
        controls=ttk.LabelFrame(right,text="生成设置",padding=10); controls.pack(fill="x")
        self.blur=tk.IntVar(value=18)
        ttk.Label(controls,text="模糊程度").pack(side="left")
        ttk.Scale(controls,from_=3,to=45,variable=self.blur,orient="horizontal",length=220).pack(side="left",padx=8)
        self.blur_label=ttk.Label(controls,text="18"); self.blur_label.pack(side="left")
        self.blur.trace_add("write",lambda *_:self.blur_label.config(text=str(self.blur.get())))
        ttk.Button(controls,text="生成当前图片",command=self.make_current).pack(side="right",padx=4)
        ttk.Button(controls,text="批量生成全部",command=self.make_all).pack(side="right",padx=4)
        self.preview=ttk.Label(right,text="选择一张图片开始",anchor="center"); self.preview.pack(fill="both",expand=True,pady=10)
        self.status=tk.StringVar(value="输出 PNG：普通查看器显示模糊层；清晰原图嵌入文件，由本软件打开。")
        ttk.Label(root,textvariable=self.status,relief="sunken",anchor="w",padding=7,wraplength=950).pack(fill="x",side="bottom")
        ttk.Button(right,text="打开隐藏图并查看清晰原图",command=self.open_output).pack(anchor="w",pady=5)
    def pick_one(self):
        p=filedialog.askopenfilename(filetypes=[("图片","*.png *.jpg *.jpeg *.webp *.bmp")])
        if p:self.files=[p];self.refresh()
    def pick_folder(self):
        d=filedialog.askdirectory()
        if not d:return
        exts=(".png",".jpg",".jpeg",".webp",".bmp")
        self.files=[os.path.join(d,n) for n in sorted(os.listdir(d)) if n.lower().endswith(exts)]
        self.refresh()
        if not self.files:messagebox.showinfo(APP,"文件夹中没有支持的图片。")
    def refresh(self):
        self.list.delete(0,"end")
        for p in self.files:self.list.insert("end",os.path.basename(p))
        if self.files:self.list.selection_set(0);self.show(self.files[0])
    def select(self,_=None):
        s=self.list.curselection()
        if s:self.show(self.files[s[0]])
    def show(self,p):
        im=Image.open(p).convert("RGB");im.thumbnail((720,440))
        self.photo=ImageTk.PhotoImage(im);self.preview.config(image=self.photo,text="")
        self.current=p;self.status.set("当前："+p)
    def output_path(self,p):
        out=os.path.join(os.path.dirname(p),"幻影坦克输出");os.makedirs(out,exist_ok=True)
        return os.path.join(out,os.path.splitext(os.path.basename(p))[0]+"_幻影坦克.png")
    def generate(self,p):
        with Image.open(p) as src:
            clear=src.convert("RGB")
            blurred=clear.filter(ImageFilter.GaussianBlur(radius=max(1,int(self.blur.get()))))
            bio=io.BytesIO();clear.save(bio,format="PNG",optimize=True)
            meta=PngImagePlugin.PngInfo()
            meta.add_itxt("MirageTank.ClearImage",base64.b64encode(bio.getvalue()).decode("ascii"),zip=True)
            meta.add_text("MirageTank.Version","1")
            dest=self.output_path(p);blurred.save(dest,format="PNG",pnginfo=meta,optimize=True)
            return dest
    def make_current(self):
        if not self.current:messagebox.showinfo(APP,"请先选择图片。");return
        try:
            out=self.generate(self.current);self.status.set("已生成："+out);messagebox.showinfo(APP,"生成成功！\n"+out)
        except Exception as e:messagebox.showerror(APP,"生成失败："+str(e))
    def make_all(self):
        if not self.files:messagebox.showinfo(APP,"请先选择文件夹。");return
        ok=0;errors=[]
        for p in self.files:
            try:self.generate(p);ok+=1
            except Exception as e:errors.append(os.path.basename(p)+": "+str(e))
        msg=f"批量完成：成功 {ok} 张，失败 {len(errors)} 张。"
        if errors:msg+="\n\n"+"\n".join(errors[:8])
        self.status.set(msg);messagebox.showinfo(APP,msg)
    def open_output(self):
        p=filedialog.askopenfilename(filetypes=[("幻影坦克 PNG","*.png")])
        if not p:return
        try:
            im=Image.open(p);payload=im.info.get("MirageTank.ClearImage")
            if not payload:messagebox.showwarning(APP,"这张 PNG 不含本软件嵌入的清晰原图数据。");return
            clear=Image.open(io.BytesIO(base64.b64decode(payload))).convert("RGB")
            win=tk.Toplevel(self.root);win.title("清晰原图");win.geometry("1000x760")
            area=ttk.Label(win,anchor="center");area.pack(fill="both",expand=True)
            def render(_=None):
                view=clear.copy();view.thumbnail((max(200,area.winfo_width()-20),max(200,area.winfo_height()-20)))
                ph=ImageTk.PhotoImage(view);area.configure(image=ph);area.image=ph
            win.bind("<Configure>",render);win.after(100,render)
        except Exception as e:messagebox.showerror(APP,"无法读取隐藏图："+str(e))

if __name__=="__main__":
    root=tk.Tk()
    try:ttk.Style().theme_use("vista")
    except:pass
    App(root);root.mainloop()
