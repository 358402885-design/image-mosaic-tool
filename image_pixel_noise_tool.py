import os, threading, queue, tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk, ImageFilter
import numpy as np

EXTS=(".png",".jpg",".jpeg",".webp",".bmp",".tif",".tiff")

class App:
    def __init__(self, root):
        self.root=root; root.title("图片像素与噪声处理工具"); root.geometry("1000x700"); root.minsize(850,600)
        self.files=[]; self.current=None; self.photo=None; self.q=queue.Queue()
        self.w=tk.StringVar(value="1920"); self.h=tk.StringVar(value="1080"); self.keep=tk.BooleanVar(value=True)
        self.dpi=tk.StringVar(value="300"); self.mode=tk.StringVar(value="不处理"); self.level=tk.IntVar(value=10)
        self.fmt=tk.StringVar(value="保持原格式"); self.out=tk.StringVar(value=os.path.join(os.path.expanduser("~"),"Pictures","处理结果"))
        self.ui(); root.after(150,self.poll)
    def ui(self):
        s=ttk.Style()
        try:s.theme_use("clam")
        except:pass
        s.configure("Title.TLabel",font=("Microsoft YaHei UI",17,"bold"))
        top=ttk.Frame(self.root,padding=14); top.pack(fill="x")
        ttk.Label(top,text="图片像素与噪声处理工具",style="Title.TLabel").pack(anchor="w")
        ttk.Label(top,text="像素尺寸 · DPI 分辨率 · 添加噪声 · 图片降噪 · 批量处理").pack(anchor="w",pady=4)
        body=ttk.Frame(self.root,padding=12); body.pack(fill="both",expand=True)
        left=ttk.Frame(body,width=300); left.pack(side="left",fill="y"); left.pack_propagate(False)
        right=ttk.Frame(body); right.pack(side="left",fill="both",expand=True,padx=(12,0))
        f=ttk.LabelFrame(left,text="图片",padding=8); f.pack(fill="x")
        ttk.Button(f,text="添加图片",command=self.add).pack(fill="x")
        ttk.Button(f,text="添加文件夹",command=self.folder).pack(fill="x",pady=4)
        self.lst=tk.Listbox(f,height=7); self.lst.pack(fill="both",expand=True); self.lst.bind("<<ListboxSelect>>",self.select)
        ttk.Button(f,text="移除选中",command=self.remove).pack(fill="x",pady=(5,0))
        b=ttk.LabelFrame(left,text="像素尺寸与分辨率",padding=8); b.pack(fill="x",pady=9)
        r=ttk.Frame(b); r.pack(fill="x")
        ttk.Label(r,text="宽").pack(side="left"); ttk.Entry(r,textvariable=self.w,width=8).pack(side="left",padx=4)
        ttk.Label(r,text="高").pack(side="left"); ttk.Entry(r,textvariable=self.h,width=8).pack(side="left",padx=4)
        ttk.Checkbutton(b,text="保持原图比例（适配输入框）",variable=self.keep).pack(anchor="w",pady=5)
        r=ttk.Frame(b); r.pack(fill="x")
        ttk.Label(r,text="DPI").pack(side="left"); ttk.Entry(r,textvariable=self.dpi,width=9).pack(side="left",padx=8)
        ttk.Label(b,text="DPI 影响打印尺寸，不改变像素宽高。默认 300。",wraplength=260).pack(anchor="w",pady=4)
        n=ttk.LabelFrame(left,text="噪声处理",padding=8); n.pack(fill="x")
        ttk.Combobox(n,textvariable=self.mode,state="readonly",values=["不处理","高斯降噪（轻度）","高斯降噪（中度）","高斯降噪（强度）","添加高斯噪声","添加椒盐噪声"]).pack(fill="x")
        ttk.Label(n,text="噪声强度").pack(anchor="w",pady=(6,0))
        ttk.Scale(n,from_=1,to=50,variable=self.level,orient="horizontal").pack(fill="x")
        self.lv=ttk.Label(n,text="10"); self.lv.pack(anchor="e"); self.level.trace_add("write",lambda *_:self.lv.config(text=str(self.level.get())))
        o=ttk.LabelFrame(left,text="输出设置",padding=8); o.pack(fill="x",pady=9)
        ttk.Combobox(o,textvariable=self.fmt,state="readonly",values=["保持原格式","PNG","JPEG","WEBP"]).pack(fill="x")
        ttk.Button(o,text="选择输出文件夹",command=self.pick).pack(fill="x",pady=5)
        ttk.Label(o,textvariable=self.out,wraplength=260).pack(anchor="w")
        ttk.Button(left,text="处理选中图片",command=self.one).pack(fill="x",pady=(3,5))
        ttk.Button(left,text="批量处理全部",command=self.all).pack(fill="x")
        pv=ttk.LabelFrame(right,text="图片预览",padding=8); pv.pack(fill="both",expand=True)
        self.preview=ttk.Label(pv,text="添加图片后显示预览",anchor="center"); self.preview.pack(fill="both",expand=True)
        self.info=ttk.Label(right,text="尚未选择图片"); self.info.pack(anchor="w",pady=8)
        self.status=tk.StringVar(value="就绪"); ttk.Label(self.root,textvariable=self.status,relief="sunken",padding=5).pack(fill="x",side="bottom")
    def add(self):
        p=filedialog.askopenfilenames(filetypes=[("图片","*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff")]); self.addpaths(p)
    def folder(self):
        d=filedialog.askdirectory()
        if d:self.addpaths([os.path.join(d,x) for x in os.listdir(d) if x.lower().endswith(EXTS)])
    def addpaths(self,paths):
        for p in paths:
            if p not in self.files and os.path.isfile(p):self.files.append(p);self.lst.insert("end",os.path.basename(p))
        if self.files and self.current is None:self.lst.selection_set(0);self.select()
    def select(self,event=None):
        sel=self.lst.curselection()
        if not sel:return
        self.current=self.files[sel[0]]
        try:
            im=Image.open(self.current); size=im.size; im=im.convert("RGB"); im.thumbnail((700,520))
            self.photo=ImageTk.PhotoImage(im);self.preview.config(image=self.photo,text="")
            self.info.config(text=f"{os.path.basename(self.current)}  |  {size[0]} × {size[1]} px")
        except Exception as e:messagebox.showerror("预览失败",str(e))
    def remove(self):
        s=self.lst.curselection()
        if s:
            i=s[0];self.lst.delete(i);self.files.pop(i);self.current=None;self.preview.config(image="",text="请选择图片");self.photo=None
    def pick(self):
        d=filedialog.askdirectory()
        if d:self.out.set(d)
    def target(self,im):
        ow,oh=im.size; ws=self.w.get().strip(); hs=self.h.get().strip()
        w=int(ws) if ws else ow; h=int(hs) if hs else oh
        if not(1<=w<=30000 and 1<=h<=30000):raise ValueError("宽高必须在 1 至 30000 像素之间")
        if self.keep.get():
            if ws and not hs:h=round(oh*w/ow)
            elif hs and not ws:w=round(ow*h/oh)
            elif ws and hs:
                k=min(w/ow,h/oh);w=max(1,round(ow*k));h=max(1,round(oh*k))
        return w,h
    def process(self,path):
        with Image.open(path) as src: im=src.copy()
        size=self.target(im)
        if im.size!=size:im=im.resize(size,Image.Resampling.LANCZOS)
        m=self.mode.get()
        if m.startswith("高斯降噪"):
            rad={"高斯降噪（轻度）":0.7,"高斯降噪（中度）":1.2,"高斯降噪（强度）":2.0}[m]
            im=im.filter(ImageFilter.MedianFilter(3)).filter(ImageFilter.GaussianBlur(rad))
        elif m=="添加高斯噪声":
            a=np.asarray(im.convert("RGB")).astype(np.float32);a+=np.random.default_rng().normal(0,self.level.get(),a.shape)
            im=Image.fromarray(np.uint8(np.clip(a,0,255)))
        elif m=="添加椒盐噪声":
            a=np.asarray(im.convert("RGB")).copy();rng=np.random.default_rng();mask=rng.random(a.shape[:2]);v=self.level.get()/1000
            a[mask<v/2]=0;a[mask>1-v/2]=255;im=Image.fromarray(a)
        dpi=float(self.dpi.get().strip() or "300")
        if not 1<=dpi<=2400:raise ValueError("DPI 必须在 1 至 2400 之间")
        ext=os.path.splitext(path)[1].lower()
        ext={"PNG":".png","JPEG":".jpg","WEBP":".webp"}.get(self.fmt.get(),ext)
        os.makedirs(self.out.get(),exist_ok=True);name=os.path.splitext(os.path.basename(path))[0]+"_processed"+ext
        dest=os.path.join(self.out.get(),name)
        if ext in (".jpg",".jpeg"):im=im.convert("RGB")
        kw={"dpi":(dpi,dpi)}
        if ext in (".jpg",".jpeg",".webp"):kw["quality"]=95
        im.save(dest,**kw);return dest
    def one(self):
        if self.current:self.start([self.current])
        else:messagebox.showinfo("提示","请先选择图片")
    def all(self):
        if self.files:self.start(list(self.files))
        else:messagebox.showinfo("提示","请先添加图片")
    def start(self,paths):
        self.status.set("正在处理……")
        def run():
            ok=[];bad=[]
            for p in paths:
                try:ok.append(self.process(p))
                except Exception as e:bad.append(os.path.basename(p)+": "+str(e))
            self.q.put((ok,bad))
        threading.Thread(target=run,daemon=True).start()
    def poll(self):
        try:
            ok,bad=self.q.get_nowait();self.status.set(f"完成：成功 {len(ok)} 张，失败 {len(bad)} 张")
            msg=f"成功处理 {len(ok)} 张。\n保存位置：{self.out.get()}"
            if bad:msg+="\n\n失败：\n"+"\n".join(bad[:10])
            messagebox.showinfo("处理结果",msg)
        except queue.Empty:pass
        self.root.after(150,self.poll)

if __name__=="__main__":
    root=tk.Tk();App(root);root.mainloop()
