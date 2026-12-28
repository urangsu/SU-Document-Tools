"""Runnable Tk desktop shell. Global drag hook intentionally deferred."""
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from pathlib import Path
from .jobs import JobQueue
from .convert import image_convert,images_to_pdf,pdf_export,pdf_to_images
from .archives import create_zip,extract_zip
from .extract import extract,save_text
from .workbook import export_workbook

C={"bg":"#10151C","panel":"#1A222D","border":"#263646","text":"#E8EDF3","muted":"#91A4B5","accent":"#61D9BE"}
class App:
    def __init__(self,root):
        self.root=root;root.title("SU Document Tools");root.geometry("1000x790");root.minsize(760,690);root.configure(bg=C["bg"])
        self.queue=JobQueue();self.sources=[];self.job_keys={};self.model=None
        sty=ttk.Style(root);sty.theme_use("clam")
        sty.configure("Dark.Treeview",background=C["panel"],fieldbackground=C["panel"],foreground=C["text"],rowheight=31,font=("Segoe UI",10),borderwidth=0)
        sty.configure("Dark.Treeview.Heading",background=C["border"],foreground=C["text"],font=("Segoe UI",10,"bold"),relief="flat")
        sty.map("Dark.Treeview",background=[("selected","#294C54")],foreground=[("selected",C["text"])])
        sty.configure("Accent.Horizontal.TProgressbar",background=C["accent"],troughcolor=C["border"],bordercolor=C["border"])
        self.sidebar=tk.Frame(root,bg=C["panel"],width=205); self.sidebar.pack(side="left",fill="y");self.sidebar.pack_propagate(False)
        self.label(self.sidebar,"SU",27,C["accent"],bold=True).pack(anchor="w",padx=25,pady=(24,0))
        self.label(self.sidebar,"Document Tools",13,bold=True).pack(anchor="w",padx=25)
        tk.Frame(self.sidebar,bg=C["border"],height=1).pack(fill="x",padx=24,pady=22)
        self.label(self.sidebar,"LOCAL WORKSPACE",9,C["muted"],bold=True).pack(anchor="w",padx=25)
        self.button(self.sidebar,"＋ 파일 선택",self.pick,True).pack(fill="x",padx=20,pady=(16,8))
        self.button(self.sidebar,"OCR 모델 설정",self.model_pick).pack(fill="x",padx=20,pady=8)
        self.button(self.sidebar,"대기 작업 취소",self.cancel).pack(fill="x",padx=20,pady=8)
        self.label(self.sidebar,"오프라인 처리\n원본 변경 없음\nDRM 우회 안 함",10,C["muted"],justify="left").pack(side="bottom",anchor="w",padx=25,pady=25)
        main=tk.Frame(root,bg=C["bg"]);main.pack(side="left",fill="both",expand=True,padx=28,pady=24)
        self.label(main,"작업 공간",24,bold=True).pack(anchor="w")
        self.label(main,"승인된 파일을 선택하고 원하는 작업을 실행하세요.",11,C["muted"]).pack(anchor="w",pady=(4,12))
        self.selected=tk.StringVar(value="선택된 파일 없음")
        tk.Label(main,textvariable=self.selected,bg=C["panel"],fg=C["text"],font=("Segoe UI",11),anchor="w",padx=16,pady=14).pack(fill="x",pady=(0,15))
        grid=tk.Frame(main,bg=C["bg"]);grid.pack(fill="x")
        cards=[("JPG","이미지 변환",lambda:self.run_image("jpg")),("PNG","투명도 지원",lambda:self.run_image("png")),("WEBP","이미지 압축",lambda:self.run_image("webp")),
        ("PDF","이미지→PDF / 병합",self.run_pdf),("PDF 편집","분리·회전·압축",self.run_pdf_edit),("PDF 이미지","페이지별 PNG",self.run_pdf_images),
        ("OCR · TXT","PDF/DOCX/이미지",lambda:self.run_text(False)),("EXCEL","표·세금계산서 후보",lambda:self.run_text(True)),("ZIP","압축 / 해제",self.run_zip),("검색 PDF","원본 이미지 + 텍스트층",self.run_searchable),("DOCX 텍스트","문단과 표 추출",lambda:self.run_text(False)),("파일 목록","다중 입력 선택",self.pick)]
        for i,(title,desc,action) in enumerate(cards):
            card=tk.Frame(grid,bg=C["panel"],highlightthickness=1,highlightbackground=C["border"],cursor="hand2")
            card.grid(row=i//3,column=i%3,sticky="nsew",padx=5,pady=5)
            h=self.label(card,title,14,C["accent"],bold=True);h.pack(anchor="w",padx=12,pady=(10,1))
            d=self.label(card,desc,9,C["muted"]);d.pack(anchor="w",padx=12,pady=(0,11))
            def enter(e,card=card):card.configure(highlightbackground=C["accent"])
            def leave(e,card=card):card.configure(highlightbackground=C["border"])
            for obj in (card,h,d):
                obj.bind("<Enter>",enter);obj.bind("<Leave>",leave);obj.bind("<Button-1>",lambda e,a=action:self.safe(a))
            card.configure(takefocus=True);card.bind("<Return>",lambda e,a=action:self.safe(a));card.bind("<space>",lambda e,a=action:self.safe(a))
        for i in range(3):grid.columnconfigure(i,weight=1)
        self.label(main,"작업 대기열",15,bold=True).pack(anchor="w",pady=(16,7))
        self.tree=ttk.Treeview(main,columns=("title","status","detail"),show="headings",style="Dark.Treeview",height=5)
        for name,title,w in (("title","작업",175),("status","상태",100),("detail","상세",300)):
            self.tree.heading(name,text=title);self.tree.column(name,width=w,minwidth=60)
        self.tree.pack(fill="both",expand=True)
        self.bar=ttk.Progressbar(main,mode="indeterminate",style="Accent.Horizontal.TProgressbar");self.bar.pack(fill="x",pady=(10,0))
        root.bind("<Control-o>",lambda _:self.pick());root.protocol("WM_DELETE_WINDOW",self.on_close);root.after(100,self.poll)
    def label(self,parent,text,size,color=None,bold=False,**kwargs):
        return tk.Label(parent,text=text,bg=parent["bg"],fg=color or C["text"],font=("Segoe UI",size,"bold" if bold else "normal"),**kwargs)
    def button(self,parent,text,func,accent=False):
        return tk.Button(parent,text=text,command=lambda:self.safe(func),bg=C["accent"] if accent else C["border"],fg=C["bg"] if accent else C["text"],activebackground="#91E8D7",activeforeground=C["bg"],font=("Segoe UI",10,"bold"),relief="flat",cursor="hand2",pady=9)
    def safe(self,func):
        try:func()
        except Exception as e:messagebox.showerror("작업 오류",str(e))
    def pick(self):
        self.sources=list(filedialog.askopenfilenames(title="승인된 일반 파일 선택"))
        self.selected.set(f"{len(self.sources)}개 파일 · "+", ".join(Path(s).name for s in self.sources[:3]) if self.sources else "선택된 파일 없음")
    def model_pick(self):
        p=filedialog.askopenfilename(title="로컬 OCR 모델 설정 JSON",filetypes=[("JSON","*.json")]);self.model=p or None
    def require(self,one=False):
        if not self.sources or (one and len(self.sources)!=1):raise ValueError("파일을 먼저 "+("하나 " if one else "")+"선택하세요.")
        return list(self.sources)
    def output(self,ext):
        return filedialog.asksaveasfilename(defaultextension=ext,filetypes=[(ext, "*"+ext)])
    def submit(self,title,action):
        key=self.queue.submit(title,action);self.tree.insert("","end",iid=key,values=(title,"대기",""))
    def run_image(self,ext):
        files=self.require()
        if len(files)==1:
            out=self.output("."+ext)
            if out:self.submit(f"{ext.upper()} 변환",lambda:image_convert(files[0],out))
        else:
            folder=filedialog.askdirectory(title="새 변환 결과 저장 폴더")
            if not folder:return
            outputs=[Path(folder)/(Path(src).stem+"."+ext) for src in files]
            if len({str(x).casefold() for x in outputs})!=len(outputs) or any(x.exists() or x.is_symlink() for x in outputs):
                raise ValueError("중복되거나 기존 출력이 있습니다. 다른 폴더를 선택하세요.")
            for src,dst in zip(files,outputs):self.submit(f"{ext.upper()} · {Path(src).name}",lambda src=src,dst=dst:image_convert(src,dst))
    def run_pdf(self):
        src=self.require();out=self.output(".pdf")
        if out:self.submit("PDF 변환/병합",lambda:pdf_export(src,out) if all(Path(x).suffix.lower()==".pdf" for x in src) else images_to_pdf(src,out))
    def run_pdf_edit(self):
        from tkinter import simpledialog
        from .convert import parse_pages
        src=self.require(True)[0]
        if Path(src).suffix.lower()!=".pdf":raise ValueError("PDF 파일 선택")
        expr=simpledialog.askstring("페이지 선택","예: 1,3-5 / 빈 값: 전체")
        if expr is None:return
        rot=simpledialog.askinteger("회전","0,90,180,270 중 선택",initialvalue=0)
        if rot is None:return
        compress=messagebox.askyesno("무손실 압축","PDF 콘텐츠 스트림을 압축할까요? (크기 감소 보장 없음)")
        pages=parse_pages(expr);out=self.output(".pdf")
        if out:self.submit("PDF 편집",lambda:pdf_export([src],out,pages,rot,compress))
    def run_pdf_images(self):
        src=self.require(True)[0];out=filedialog.askdirectory(title="출력 폴더 선택")
        if out:self.submit("PDF 페이지 이미지",lambda:pdf_to_images(src,out))
    def run_text(self,xlsx):
        src=self.require(True)[0];out=self.output(".xlsx" if xlsx else ".txt");model=self.model
        if out:self.submit("문서 인식",lambda:export_workbook(extract(src,model),out,src) if xlsx else save_text(extract(src,model),out))
    def run_searchable(self):
        from .searchable import export_searchable_pdf
        src=self.require(True)[0];model=self.model
        if not model:raise ValueError("승인된 로컬 OCR 모델 JSON 파일을 먼저 지정하세요.")
        font=filedialog.askopenfilename(title="한글용 승인 Unicode TrueType 글꼴 (ASCII는 취소 가능)",filetypes=[("TrueType","*.ttf")]) or None
        out=self.output(".pdf")
        if out:self.submit("검색 가능 PDF",lambda:export_searchable_pdf(src,out,extract(src,model),font))
    def run_zip(self):
        src=self.require()
        if len(src)==1 and Path(src[0]).suffix.lower()==".zip" and messagebox.askyesno("압축 해제","ZIP을 새 폴더에 해제할까요?"):
            from tkinter import simpledialog
            base=filedialog.askdirectory();name=simpledialog.askstring("새 폴더","폴더 이름")
            if base and name and Path(name).name==name and name not in (".",".."):self.submit("ZIP 해제",lambda:extract_zip(src[0],Path(base)/name))
        else:
            out=self.output(".zip")
            if out:self.submit("ZIP 압축",lambda:create_zip(src,out))
    def poll(self):
        from queue import Empty
        while True:
            try:key,state,detail=self.queue.events.get_nowait()
            except Empty:break
            if self.tree.exists(key):
                title=self.tree.item(key,"values")[0]
                self.tree.item(key,values=(title,{"queued":"대기","running":"처리 중","complete":"완료","failed":"실패","cancelled":"취소"}[state],detail))
        running=any(j.state=="running" for j in self.queue.jobs.values())
        if running and not getattr(self,"animating",False):self.bar.start(12);self.animating=True
        if not running and getattr(self,"animating",False):self.bar.stop();self.animating=False
        self.root.after(100,self.poll)
    def cancel(self):
        for key in self.tree.selection():self.queue.cancel(key)
    def on_close(self):
        if any(j.state=="running" for j in self.queue.jobs.values()):
            messagebox.showinfo("처리 중","진행 중인 작업이 끝난 뒤 종료해 주세요.");return
        self.queue.close();self.root.destroy()

def main():
    from .safety import enable_offline_guard
    enable_offline_guard()
    root=tk.Tk();App(root);root.mainloop()

if __name__=="__main__": main()
