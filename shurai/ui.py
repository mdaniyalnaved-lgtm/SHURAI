from __future__ import annotations
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
import threading, queue, time, json, math, os, datetime, sys
from pathlib import Path
from dataclasses import replace
from .config import Settings, Secrets, data_dir, MODELS, MODES, PROVIDERS, LOCAL_MODELS
from . import __version__
from .storage import Store
from .agent import Agent,local_intent
from .policy import root_path, redact, looks_secret
from . import system,media,workflows
from .tools import Registry
from .policy import ApprovalBroker

BG="#0a101a"; PANEL="#111c2a"; PANEL2="#162335"; FIELD="#0e1825"; BORDER="#25394c"
FG="#e5edf7"; MUTED="#91a6bd"; ACCENT="#6de2db"; BLUE="#50a8fd"; DANGER="#f49397"
FONT="Segoe UI" if os.name=="nt" else "DejaVu Sans"

def button(parent,text,command,primary=False,**kwargs):
    return tk.Button(parent,text=text,command=command,bg=ACCENT if primary else PANEL2,fg=BG if primary else FG,
        activebackground="#92f5e9" if primary else BORDER,activeforeground=BG if primary else FG,
        bd=0,highlightthickness=0,relief="flat",font=(FONT,10,"bold" if primary else "normal"),padx=14,pady=9,cursor="hand2",**kwargs)
def label(parent,text="",size=10,fg=FG,bg=PANEL,weight="normal",**kwargs):
    return tk.Label(parent,text=text,bg=bg,fg=fg,font=(FONT,size,weight),**kwargs)
def text_area(parent,height=5,**kwargs):
    return tk.Text(parent,bg=FIELD,fg=FG,insertbackground=ACCENT,selectbackground="#285369",bd=0,
                    relief="flat",font=(FONT,11),padx=12,pady=10,wrap="word",height=height,**kwargs)
def entry(parent,var,show=None,width=50):
    return tk.Entry(parent,textvariable=var,show=show or "",width=width,bg=FIELD,fg=FG,insertbackground=ACCENT,
                    bd=0,relief="flat",font=(FONT,11),highlightthickness=1,highlightbackground=BORDER,highlightcolor=ACCENT)
def frame(parent,bg=PANEL,**kwargs):return tk.Frame(parent,bg=bg,**kwargs)

class App:
    def __init__(self,root,data=None):
        self.root=root;self.data=Path(data or data_dir());self.data.mkdir(parents=True,exist_ok=True)
        self.settings=Settings.load(self.data/"settings.json");self.secrets=Secrets();self.store=Store(self.data/"shurai.sqlite3")
        self.events=queue.Queue();self.worker=None;self.stop=threading.Event();self.voice_stop=threading.Event()
        self.voice_worker=None;self.approval=None;self.screen_preview=None;self.last_location=None;self.history=[];self.transcript=[]
        self.running=False;self.capture_busy=False;self.streaming="";self.task_start=0;self.view="Assistant";self.tick=0
        self.status=tk.StringVar(value="Ready");self.mode=tk.StringVar(value=self.settings.mode)
        self.budget=tk.StringVar();self.connection=tk.StringVar();self.root.title("SHURAI • Personal desktop AI")
        self.root.geometry("1240x820");self.root.minsize(970,660);self.root.configure(bg=BG)
        self.root.protocol("WM_DELETE_WINDOW",self.close);self.root.bind("<Control-Escape>",lambda e:self.emergency())
        self.root.bind("<Escape>",lambda e:self.emergency() if self.running else None)
        self.style=ttk.Style();self.style.theme_use("clam")
        self.style.configure("TCombobox",fieldbackground=FIELD,background=PANEL2,foreground=FG,arrowcolor=ACCENT,bordercolor=BORDER,
            lightcolor=PANEL,darkcolor=PANEL,selectbackground=FIELD,selectforeground=FG,padding=6)
        self.style.map("TCombobox",fieldbackground=[("readonly",FIELD)],foreground=[("readonly",FG)],selectbackground=[("readonly",FIELD)])
        self.style.configure("Treeview",background=FIELD,fieldbackground=FIELD,foreground=FG,rowheight=32,borderwidth=0,font=(FONT,10))
        self.style.configure("Treeview.Heading",background=PANEL2,foreground=ACCENT,font=(FONT,10,"bold"),padding=7)
        self.style.map("Treeview",background=[("selected","#25495f")])
        self.style.configure("Horizontal.TProgressbar",background=ACCENT,troughcolor=FIELD,bordercolor=FIELD,lightcolor=ACCENT,darkcolor=ACCENT)
        self.shell();self.show("Assistant");self.poll();self.animate();self.refresh_top()
        if self.settings.provider=="ollama":
            self.add_message("assistant","SHURAI is configured for free local AI via Ollama. Start Ollama, install the selected model, then type “test local AI”. No API key needed.")
        elif self.settings.provider=="openai" and self.secrets.get():
            self.add_message("assistant","OpenAI is selected. Try “test API” to verify this separately billed provider.")
        else:self.add_message("assistant","Local commands are ready. Try “system status” or choose Ollama in Settings for free reasoning.")
        self.root.after(1400,self.reminder_tick)

    def shell(self):
        self.root.grid_rowconfigure(1,weight=1);self.root.grid_columnconfigure(1,weight=1)
        header=frame(self.root,BG,height=62);header.grid(row=0,column=0,columnspan=2,sticky="ew");header.pack_propagate(False)
        left=frame(header,BG);left.pack(side="left",padx=24)
        label(left,"S H U R A I",17,ACCENT,BG,"bold").pack(side="left",pady=16)
        label(left,"  /  DESKTOP INTELLIGENCE",9,MUTED,BG).pack(side="left")
        right=frame(header,BG);right.pack(side="right",padx=18)
        label(right,textvariable=self.connection,fg=ACCENT,bg=BG).pack(side="left",padx=12)
        label(right,textvariable=self.budget,fg=MUTED,bg=BG).pack(side="left",padx=12)
        button(right,"STOP  ·  Ctrl+Esc",self.emergency).pack(side="left")
        sidebar=frame(self.root,PANEL,width=205);sidebar.grid(row=1,column=0,sticky="nsw",padx=(14,8),pady=(0,14));sidebar.pack_propagate(False)
        label(sidebar,"WORKSPACE",9,MUTED,PANEL,"bold").pack(anchor="w",padx=17,pady=(22,12))
        self.nav={}
        for name,icon in [("Assistant","◉"),("Tasks","▤"),("System","▥"),("Memory","◇"),("Workflows","↳"),("Reminders","◷"),("Settings","⚙")]:
            b=button(sidebar,f"{icon}   {name}",lambda n=name:self.show(n),anchor="w")
            b.pack(fill="x",padx=10,pady=3);self.nav[name]=b
        foot=frame(sidebar);foot.pack(side="bottom",fill="x",padx=17,pady=20)
        label(foot,"EXECUTION MODE",9,MUTED,weight="bold").pack(anchor="w",pady=(0,7))
        self.modebox=ttk.Combobox(foot,textvariable=self.mode,values=MODES,state="readonly",width=14)
        self.modebox.pack(fill="x");self.modebox.bind("<<ComboboxSelected>>",self.change_mode)
        label(foot,f"v{__version__}  •  Local first",9,MUTED).pack(anchor="w",pady=(14,0))
        self.body=frame(self.root,BG);self.body.grid(row=1,column=1,sticky="nsew",padx=(8,14),pady=(0,14))
    def change_mode(self,_=None):
        if self.running or self.capture_busy:
            self.mode.set(self.settings.mode);return
        self.settings.mode=self.mode.get();self.settings.save(self.data/"settings.json");self.refresh_top()
    def refresh_top(self):
        if self.settings.provider=="ollama":
            self.connection.set("●  OLLAMA · LOCAL")
            self.budget.set("$0 API charges")
        elif self.settings.provider=="openai":
            self.connection.set("●  OFFLINE" if self.mode.get()=="Offline" or not self.secrets.get() else "●  OPENAI SELECTED")
            self.budget.set(f"${self.store.spent():.3f} / ${self.settings.monthly_usd:.2f} est.")
        else:
            self.connection.set("●  LOCAL COMMANDS")
            self.budget.set("$0 API charges")
    def show(self,name):
        self.view=name
        for n,b in self.nav.items():b.configure(bg=BORDER if n==name else PANEL,fg=ACCENT if n==name else FG)
        for child in self.body.winfo_children():child.destroy()
        getattr(self,"page_"+name.lower())()
    def page_header(self,title,subtitle):
        label(self.body,title,23,FG,BG,"bold").pack(anchor="w",pady=(6,4))
        label(self.body,subtitle,10,MUTED,BG,wraplength=840,justify="left").pack(anchor="w",pady=(0,16))
    def page_assistant(self):
        self.page_header("Assistant","Your workspace, intelligence and tools in one place.")
        layout=frame(self.body,BG);layout.pack(fill="both",expand=True)
        layout.columnconfigure(0,weight=1);layout.columnconfigure(1,minsize=258);layout.rowconfigure(0,weight=1)
        chat=frame(layout);chat.grid(row=0,column=0,sticky="nsew",padx=(0,10))
        top=frame(chat);top.pack(fill="x",padx=15,pady=12)
        label(top,"CONVERSATION",9,MUTED,weight="bold").pack(side="left")
        button(top,"Clear",self.clear_chat).pack(side="right")
        self.chat=text_area(chat,10,state="disabled");self.chat.pack(fill="both",expand=True,padx=10,pady=(0,10))
        self.chat.tag_configure("user",foreground=ACCENT,font=(FONT,10,"bold"),spacing1=14)
        self.chat.tag_configure("assistant",foreground=BLUE,font=(FONT,10,"bold"),spacing1=14)
        self.chat.tag_configure("body",foreground=FG,spacing1=5,spacing3=7,lmargin1=3,lmargin2=3)
        self.chat.tag_configure("partial",foreground=MUTED,spacing1=8)
        self.render_chat()
        box=frame(chat,FIELD);box.pack(fill="x",padx=10,pady=(0,10))
        self.input=text_area(box,3);self.input.pack(fill="x");self.input.bind("<Return>",self.enter)
        controls=frame(box,FIELD);controls.pack(fill="x",padx=8,pady=(0,8))
        button(controls,"Mic",self.voice_input).pack(side="left",padx=(0,5))
        button(controls,"Screen",self.screen).pack(side="left",padx=5)
        button(controls,"Research",lambda:self.send(research=True)).pack(side="left",padx=5)
        button(controls,"Send  ↗",self.send,primary=True).pack(side="right")
        side=frame(layout);side.grid(row=0,column=1,sticky="nsew")
        label(side,"SHURAI CORE",10,MUTED,weight="bold").pack(pady=(18,0))
        self.orb=tk.Canvas(side,bg=PANEL,width=240,height=242,highlightthickness=0);self.orb.pack(pady=5)
        label(side,textvariable=self.status,bg=PANEL,fg=ACCENT,weight="bold",wraplength=225).pack(pady=(2,14))
        tk.Frame(side,height=1,bg=BORDER).pack(fill="x",padx=15,pady=(0,16))
        label(side,"QUICK ACTIONS",9,MUTED,weight="bold").pack(anchor="w",padx=15,pady=(0,7))
        for txt,cmd in [("System diagnostics","system status"),("Find duplicates","find duplicates"),("Preview organization","preview organization"),("Preview projects","preview projects"),("Open VS Code","open vs code")]:
            button(side,txt,lambda c=cmd:self.submit(c),anchor="w").pack(fill="x",padx=13,pady=5)
        tk.Frame(side,height=1,bg=BORDER).pack(fill="x",padx=15,pady=15)
        label(side,"PRIVACY",9,MUTED,weight="bold").pack(anchor="w",padx=15)
        label(side,"Screen and mic off by default.\nFile access requires approval.",9,MUTED,justify="left",wraplength=224).pack(anchor="w",padx=15,pady=7)
        label(side,"Scope: "+(Path(self.settings.scope).name if self.settings.scope else "not selected"),9,ACCENT,wraplength=225).pack(anchor="w",padx=15,pady=5)
    def animate(self):
        self.tick+=1
        if self.view=="Assistant" and hasattr(self,"orb") and self.orb.winfo_exists():
            c=self.orb;c.delete("all");cx=120;cy=118
            for i in range(6):
                r=110-i*5;c.create_oval(cx-r,cy-r,cx+r,cy+r,outline=["#162c3d","#193b4b","#1a4756","#1d5962","#246b70","#286d73"][i])
            for i in range(3):
                r=94-i*13
                c.create_arc(cx-r,cy-r,cx+r,cy+r,start=(self.tick*(2+i)*(1 if i%2==0 else -1))%360,extent=55+i*25,style="arc",outline=ACCENT if i==0 else BLUE,width=2)
            pulse=3*math.sin(self.tick/9) if self.running else math.sin(self.tick/18)
            for i in range(12):
                r=61-i*4+pulse; v=48+i*6
                c.create_oval(cx-r,cy-r,cx+r,cy+r,fill=f"#{max(8,v//4):02x}{v:02x}{min(180,v+16):02x}",outline="")
            c.create_oval(cx-15,cy-15,cx+15,cy+15,fill="#78f4e3",outline="")
            c.create_text(cx,230,text="PROCESSING" if self.running else "STANDBY",fill=MUTED,font=(FONT,9,"bold"))
        self.root.after(80 if self.view=="Assistant" else 300,self.animate)
    def add_message(self,role,text):
        self.transcript.append((role,redact(text)));self.transcript=self.transcript[-80:];self.render_chat()
    def render_chat(self):
        if self.view!="Assistant" or not hasattr(self,"chat") or not self.chat.winfo_exists():return
        self.chat.configure(state="normal");self.chat.delete("1.0","end")
        for role,t in self.transcript[-40:]:
            self.chat.insert("end",("YOU" if role=="user" else "SHURAI")+"\n",role)
            self.chat.insert("end",t+"\n","body")
        if self.streaming:
            self.chat.insert("end","SHURAI · streaming\n","assistant");self.chat.insert("end",self.streaming[-12000:],"partial")
        self.chat.configure(state="disabled");self.chat.see("end")
    def clear_chat(self):
        if self.running:return
        self.last_location=None;self.history=[];self.transcript=[];self.streaming="";self.render_chat()
    def enter(self,event):
        if event.state&1:return None
        self.send();return "break"
    def send(self,research=False):
        if self.view!="Assistant":return
        text=self.input.get("1.0","end").strip()
        if not text:return
        if research:
            if self.settings.provider!="openai" or self.settings.mode=="Offline" or not self.secrets.get():
                messagebox.showinfo("Web research","Live web research is unavailable with local-only AI. No paid request was made.");return
            if not messagebox.askyesno("Web research","Send this query to OpenAI with web search enabled? Search incurs extra API costs. Private files and chat history are excluded."):return
        if self.submit(text,research=research): self.input.delete("1.0","end")
    def submit(self,text,research=False,image=None):
        if self.running or self.capture_busy or (self.voice_worker and self.voice_worker.is_alive()):
            self.status.set("Busy · stop or wait");return False
        if text.strip().casefold() in ("stop everything","stop","emergency stop"):
            self.emergency();return True
        self.voice_stop.set();self.stop=threading.Event();self.running=True;self.task_start=time.monotonic();self.streaming=""
        self.add_message("user",text+(" [screen attached]" if image else " [web research]" if research else ""))
        self.status.set("Starting task");settings=replace(self.settings)
        key=self.secrets.get() if settings.provider=="openai" else ""
        intent=local_intent(text)
        use_history=bool(settings.can_reason(key) and not research and not image and (settings.mode=="Conversation" or not intent) and not (intent and intent[0]=="test_api"))
        history=list(self.history) if use_history else []
        last_location=self.last_location
        def work():
            agent=None
            try:
                agent=Agent(self.store,settings,key,self.ask,self.stop,self.emit,last_location=last_location)
                answer=agent.run(text,history,research,image)
            except Exception as e:
                answer="Task failed: "+type(e).__name__+". Review setup or try a smaller task."
            self.events.put(("done",(answer,text,use_history and agent is not None and not agent.used_tools and not looks_secret(text) and not answer.startswith(("SHURAI:","Stopped.","Task failed:")),agent.last_location if agent else last_location)))
        self.worker=threading.Thread(target=work,daemon=True);self.worker.start();return True
    def emit(self,kind,value):self.events.put((kind,value))
    def ask(self,name,preview,stop):
        request={"name":name,"preview":preview,"event":threading.Event(),"decision":False}
        self.events.put(("approval",request));deadline=time.monotonic()+85
        while not stop.is_set() and time.monotonic()<deadline:
            if request["event"].wait(.15):return request["decision"] and not stop.is_set()
        self.events.put(("expire",request));return False
    def show_approval(self,r):
        if self.stop.is_set() or r["event"].is_set():r["event"].set();return
        if self.approval:self.resolve_approval(False)
        win=tk.Toplevel(self.root);win.title("SHURAI • Action approval");win.configure(bg=PANEL);win.geometry("720x590");win.transient(self.root)
        win.protocol("WM_DELETE_WINDOW",lambda:self.resolve_approval(False));win.bind("<Escape>",lambda e:self.resolve_approval(False))
        self.approval=(win,r);label(win,"Review requested action",20,FG,PANEL,"bold").pack(anchor="w",padx=20,pady=(20,5))
        label(win,r["name"].replace("_"," ").title(),13,ACCENT).pack(anchor="w",padx=20)
        label(win,"Only approve if the entire action and any data disclosure are expected.",10,MUTED,wraplength=650).pack(anchor="w",padx=20,pady=8)
        t=text_area(win,16);t.pack(fill="both",expand=True,padx=20,pady=8)
        t.insert("1.0",json.dumps(r["preview"],ensure_ascii=False,indent=2));t.configure(state="disabled")
        row=frame(win);row.pack(fill="x",padx=20,pady=(5,20))
        button(row,"Deny",lambda:self.resolve_approval(False)).pack(side="left")
        button(row,"Approve once",lambda:self.resolve_approval(True),primary=True).pack(side="right")
        win.lift();win.focus_force()
    def resolve_approval(self,decision):
        if not self.approval:return
        win,r=self.approval;self.approval=None;r["decision"]=decision;r["event"].set();win.destroy()
    def emergency(self):
        self.stop.set();self.voice_stop.set();self.resolve_approval(False)
        if self.capture_busy and not self.screen_preview:
            self.capture_busy=False;self.root.deiconify()
        if self.screen_preview and self.screen_preview.winfo_exists():
            self.screen_preview.destroy();self.screen_preview=None;self.capture_busy=False
        self.status.set("Stopping…" if self.running else "Stopped")
    def poll(self):
        rerender=False
        for _ in range(300):
            try:kind,value=self.events.get_nowait()
            except queue.Empty:break
            if kind=="status":self.status.set(value)
            elif kind=="delta":self.streaming+=value;rerender=True
            elif kind=="approval":self.show_approval(value)
            elif kind=="expire" and self.approval and self.approval[1] is value:self.resolve_approval(False)
            elif kind=="done":
                self.running=False;self.streaming="";answer,text,cloud=value[:3]
                if len(value)>3:self.last_location=value[3]
                if cloud:
                    self.history.extend([("user",redact(text)),("assistant",redact(answer))]);self.history=self.history[-8:]
                self.add_message("assistant",answer);self.refresh_top()
                if self.settings.speak and not self.stop.is_set():self.speak(answer)
                if self.view=="Tasks":self.show("Tasks")
            elif kind=="voice":
                self.status.set("Microphone off")
                if self.view!="Assistant":self.show("Assistant")
                self.input.delete("1.0","end");self.input.insert("1.0",value)
                if not value:messagebox.showinfo("Microphone","No speech recognized. Check your Windows speech language and input device.")
            elif kind=="media_error":self.status.set("Media off");messagebox.showwarning("SHURAI",str(value))
            elif kind=="spoken":self.status.set("Ready")
            elif kind=="system":self.draw_system(value)
        if rerender:self.render_chat()
        self.root.after(60,self.poll)
    def voice_input(self):
        if self.running or (self.voice_worker and self.voice_worker.is_alive()):return
        self.voice_stop=threading.Event();self.status.set("●  Microphone active · locally listening")
        def work():
            try:self.events.put(("voice",media.listen(self.voice_stop)))
            except Exception as e:self.events.put(("media_error",str(e)))
        self.voice_worker=threading.Thread(target=work,daemon=True);self.voice_worker.start()
    def speak(self,text):
        if self.voice_worker and self.voice_worker.is_alive():return
        self.voice_stop=threading.Event();self.status.set("Speaking · AI text via Windows voice")
        def work():
            try:media.speak(text,self.voice_stop);self.events.put(("spoken",None))
            except Exception as e:self.events.put(("media_error",str(e)))
        self.voice_worker=threading.Thread(target=work,daemon=True);self.voice_worker.start()
    def screen(self):
        if self.running or self.capture_busy:return
        key=self.secrets.get() if self.settings.provider=="openai" else ""
        if not self.settings.can_reason(key):
            messagebox.showinfo("Screen","Select an Ollama vision model in Settings or configure a compatible cloud provider.");return
        if self.settings.provider=="ollama" and not LOCAL_MODELS[self.settings.local_model]["vision"]:
            messagebox.showinfo("Screen","Select qwen3-vl:4b-instruct or another supported vision model in Settings.");return
        prompt=self.input.get("1.0","end").strip() or "Describe the visible screen and explain any errors."
        if not messagebox.askyesno("Capture screenshot","SHURAI will briefly hide and capture all monitors locally. You will review the image and can crop it before any AI processing. Close sensitive windows first. Continue?"):return
        self.capture_busy=True;self.status.set("Capturing screen locally");self.root.withdraw()
        def cap():
            if not self.capture_busy:return
            try:img=media.capture_desktop()
            except Exception as e:
                self.capture_busy=False;self.root.deiconify();self.status.set("Ready");messagebox.showerror("Capture failed",str(e));return
            self.root.deiconify();self.preview_screen(img,prompt)
        self.root.after(500,cap)
    def preview_screen(self,img,prompt):
        from PIL import ImageTk
        win=tk.Toplevel(self.root);self.screen_preview=win;win.title("Review screen capture");win.configure(bg=PANEL);win.transient(self.root)
        self.status.set("Screen preview · local only")
        def close():
            self.capture_busy=False;self.screen_preview=None;self.status.set("Ready");win.destroy()
        win.protocol("WM_DELETE_WINDOW",close)
        label(win,"Review screenshot before sending",17,FG,PANEL,"bold").pack(padx=15,pady=10)
        label(win,"Drag to select only the region you want analyzed. No selection sends the full image.",10,MUTED).pack(padx=15)
        small=img.copy();small.thumbnail((min(1000,self.root.winfo_screenwidth()-80),min(600,self.root.winfo_screenheight()-230)))
        photo=ImageTk.PhotoImage(small);c=tk.Canvas(win,width=small.width,height=small.height,highlightthickness=0,bg=FIELD);c.pack(padx=15,pady=10)
        c.create_image(0,0,image=photo,anchor="nw");c.image=photo
        selection={}
        def begin(e):
            c.delete("selection");selection.update(x=e.x,y=e.y,x2=e.x,y2=e.y)
        def drag(e):
            selection.update(x2=e.x,y2=e.y);c.delete("selection");c.create_rectangle(selection["x"],selection["y"],e.x,e.y,outline=ACCENT,width=3,tags="selection")
        c.bind("<Button-1>",begin);c.bind("<B1-Motion>",drag)
        def send():
            chosen=img
            if selection:
                x1,x2=sorted((selection["x"],selection["x2"]));y1,y2=sorted((selection["y"],selection["y2"]))
                if x2-x1<10 or y2-y1<10:messagebox.showwarning("Selection","Select a larger region or clear the selection.");return
                sx=img.width/small.width;sy=img.height/small.height
                chosen=img.crop((max(0,int(x1*sx)),max(0,int(y1*sy)),min(img.width,int(x2*sx)),min(img.height,int(y2*sy))))
            target="local Ollama on this computer (no API charges)" if self.settings.provider=="ollama" else "OpenAI (a billed cloud request)"
            if not messagebox.askyesno("Analyze image","Process this exact image/region and prompt using "+target+"? Image contents may include private text.",parent=win):return
            data=media.image_bytes(chosen);close();self.submit(prompt,image=data)
        row=frame(win);row.pack(fill="x",padx=15,pady=(0,15))
        button(row,"Cancel",close).pack(side="left")
        button(row,"Clear selection",lambda:(selection.clear(),c.delete("selection"))).pack(side="left",padx=10)
        button(row,"Analyze selected image",send,primary=True).pack(side="right")
    def tree(self,parent,cols,rows,widths=None):
        tree=ttk.Treeview(parent,columns=cols,show="headings")
        for i,h in enumerate(cols):
            tree.heading(h,text=h);tree.column(h,width=(widths[i] if widths else 140),anchor="w")
        sb=ttk.Scrollbar(parent,orient="vertical",command=tree.yview);tree.configure(yscrollcommand=sb.set)
        for row in rows:tree.insert("","end",values=row)
        sb.pack(side="right",fill="y");tree.pack(fill="both",expand=True);return tree
    def page_tasks(self):
        self.page_header("Mission control","Task state, approval history and recovery journals. Interrupted tasks never restart automatically.")
        row=frame(self.body,BG);row.pack(fill="x",pady=(0,10))
        button(row,"Refresh",lambda:self.show("Tasks")).pack(side="left")
        button(row,"Stop active task",self.emergency).pack(side="left",padx=10)
        label(row,textvariable=self.status,fg=ACCENT,bg=BG).pack(side="right")
        section=frame(self.body);section.pack(fill="both",expand=True,pady=(0,12))
        self.tree(section,("Task ID","Type","Status","Time"),[(r["id"],r["title"],r["status"],time.strftime("%H:%M:%S",time.localtime(r["at"]))) for r in self.store.tasks()],[120,250,120,120])
        label(self.body,"ACTIVITY JOURNAL",10,MUTED,BG,"bold").pack(anchor="w",pady=(5,8))
        section=frame(self.body);section.pack(fill="both",expand=True)
        self.tree(section,("Task ID","Event","Tool","Time"),[(r["task"],r["kind"],r["detail"],time.strftime("%H:%M:%S",time.localtime(r["at"]))) for r in self.store.events()],[120,150,230,110])
        label(self.body,"Reversal journals remain local. Use “undo <journal ID>” in Assistant.",9,MUTED,BG).pack(anchor="w",pady=8)
        journals=self.store.query("SELECT id,state,root FROM undo ORDER BY rowid DESC LIMIT 5")
        if journals:label(self.body,"Recent journals: "+", ".join(r["id"]+" ("+r["state"]+")" for r in journals),9,ACCENT,BG,wraplength=750).pack(anchor="w")
    def page_system(self):
        self.page_header("System telemetry","Live local hardware statistics. No cloud requests are required.")
        self.system_panel=frame(self.body);self.system_panel.pack(fill="both",expand=True)
        button(self.body,"Refresh",self.get_system,primary=True).pack(anchor="e",pady=10)
        label(self.system_panel,"Collecting hardware data…",12,MUTED).pack(pady=30)
        self.get_system()
    def get_system(self):
        def work():
            try:self.events.put(("system",(system.diagnostics(),system.top_processes())))
            except Exception as e:self.events.put(("media_error","Diagnostics failed: "+str(e)))
        threading.Thread(target=work,daemon=True).start()
    def draw_system(self,value):
        if self.view!="System" or not self.system_panel.winfo_exists():return
        d,procs=value
        for w in self.system_panel.winfo_children():w.destroy()
        grid=frame(self.system_panel);grid.pack(fill="x",padx=14,pady=15)
        for i,(title,pct,detail) in enumerate([("CPU",d["cpu_percent"],f"{d['cpu_threads']} threads"),
                     ("RAM",d["ram_percent"],f"{d['ram_used_gb']} / {d['ram_total_gb']} GB"),
                     ("STORAGE",d["disk_percent"],f"{d['disk_free_gb']} GB free")]):
            grid.columnconfigure(i,weight=1);box=frame(grid,PANEL2);box.grid(row=0,column=i,sticky="ew",padx=6)
            label(box,title,10,MUTED,PANEL2,"bold").pack(anchor="w",padx=14,pady=(14,4))
            label(box,f"{pct:.1f}%",28,ACCENT,PANEL2,"bold").pack(anchor="w",padx=14)
            ttk.Progressbar(box,value=pct,maximum=100).pack(fill="x",padx=14,pady=8)
            label(box,detail,10,MUTED,PANEL2).pack(anchor="w",padx=14,pady=(0,14))
        label(self.system_panel,"GPU  ·  "+str(d["gpu"]),11,FG,wraplength=800,justify="left").pack(anchor="w",padx=20,pady=7)
        label(self.system_panel,f"Battery: {d['battery_percent']}%  |  Network: {d['network_received_mb']} MB received / {d['network_sent_mb']} MB sent",10,MUTED).pack(anchor="w",padx=20,pady=7)
        label(self.system_panel,"TOP MEMORY CONSUMERS",10,ACCENT,weight="bold").pack(anchor="w",padx=20,pady=10)
        f=frame(self.system_panel);f.pack(fill="both",expand=True,padx=20,pady=(0,20))
        self.tree(f,("Process","RAM (MB)"),[(p["name"],p["ram_mb"]) for p in procs],[370,160])
    def page_memory(self):
        self.page_header("Memory","Explicitly saved preferences remain local. Cloud disclosure requires recall approval. Never save secrets.")
        bar=frame(self.body,BG);bar.pack(fill="x",pady=(0,10))
        s=tk.StringVar();entry(bar,s,width=28).pack(side="left",ipady=7);button(bar,"Search",lambda:refresh()).pack(side="left",padx=7)
        listing=frame(self.body);listing.pack(fill="both",expand=True)
        def refresh():
            for w in listing.winfo_children():w.destroy()
            self.mem_tree=self.tree(listing,("ID","Preference","Saved"),[(r["id"],r["text"],time.strftime("%Y-%m-%d",time.localtime(r["at"]))) for r in self.store.memories() if s.get().casefold() in r["text"].casefold()],[65,510,110])
        def select():
            sel=self.mem_tree.selection();return self.mem_tree.item(sel[0])["values"] if sel else None
        def modify(edit=False):
            if not self.settings.memory:messagebox.showinfo("Memory","Enable memory in Settings.");return
            val=select() if edit else None
            if edit and not val:return
            t=simpledialog.askstring("Memory","Preference:",initialvalue=val[1] if val else "",parent=self.root)
            if t:
                try:
                    if looks_secret(t):raise ValueError("Possible secret. Not saved.")
                    if edit:self.store.edit_memory(val[0],t)
                    else:self.store.remember(t)
                    refresh()
                except ValueError as e:messagebox.showerror("Memory",str(e))
        def delete():
            val=select()
            if val and messagebox.askyesno("Memory","Delete selected preference?"):self.store.forget(val[0]);refresh()
        def export():
            p=filedialog.asksaveasfilename(defaultextension=".json",filetypes=[("JSON","*.json")])
            if p:
                try:Path(p).write_text(json.dumps(self.store.memories(),ensure_ascii=False,indent=2),encoding="utf-8")
                except OSError as e:messagebox.showerror("Export",str(e))
        button(bar,"Add",modify,primary=True).pack(side="right")
        button(bar,"Edit",lambda:modify(True)).pack(side="right",padx=5)
        button(bar,"Delete",delete).pack(side="right",padx=5)
        button(bar,"Export",export).pack(side="right",padx=5)
        refresh()
    def page_workflows(self):
        self.page_header("Workflows","Create, review and run bounded local routines. Each sensitive action still requires approval.")
        view=frame(self.body);view.pack(fill="both",expand=True)
        name=tk.StringVar(value="Study setup");bar=frame(view);bar.pack(fill="x",padx=18,pady=14)
        label(bar,"Workflow name",10,MUTED).pack(side="left",padx=(0,10))
        entry(bar,name,width=28).pack(side="left",ipady=7)
        saved=tk.StringVar();names=[w["name"] for w in workflows.list_workflows(self.store)]
        pick=ttk.Combobox(bar,textvariable=saved,values=names,state="readonly",width=22);pick.pack(side="right")
        label(bar,"Load saved",10,MUTED).pack(side="right",padx=8)
        label(view,"STEPS  ·  JSON data, not code",10,ACCENT,weight="bold").pack(anchor="w",padx=18)
        editor=text_area(view,12);editor.pack(fill="both",expand=True,padx=18,pady=10)
        def load_steps(data):
            editor.delete("1.0","end");editor.insert("1.0",json.dumps(data,indent=2))
        load_steps([{"tool":"system_status","args":{}},{"tool":"open_application","args":{"app":"notepad"}},{"tool":"set_reminder","args":{"text":"Review lecture notes","minutes":25}}])
        def selected(_=None):
            for w in workflows.list_workflows(self.store):
                if w["name"]==saved.get():name.set(w["name"]);load_steps(w["steps"]);break
        pick.bind("<<ComboboxSelected>>",selected)
        label(view,"Available steps: system_status, top_memory_apps, find_files, find_recent_files, find_duplicates, preview_organization, open_application, set_reminder, inspect_dataset.",9,MUTED,wraplength=800,justify="left").pack(anchor="w",padx=18)
        def get_steps():
            steps=json.loads(editor.get("1.0","end"))
            reg=Registry(self.settings.scope,self.store,ApprovalBroker(lambda *a:False,threading.Event()),threading.Event())
            workflows.validate_steps(steps,reg);return steps
        def save():
            try:
                steps=get_steps();workflows.save_workflow(self.store,name.get().strip(),steps)
                pick.configure(values=[w["name"] for w in workflows.list_workflows(self.store)]);self.status.set("Workflow saved")
            except Exception as e:messagebox.showerror("Workflow",str(e))
        def delete():
            if saved.get() and messagebox.askyesno("Workflow","Delete selected saved workflow?"):
                workflows.delete_workflow(self.store,saved.get());self.show("Workflows")
        def run():
            if self.running or self.capture_busy:return
            try:steps=get_steps()
            except Exception as e:messagebox.showerror("Workflow",str(e));return
            settings=replace(self.settings);self.stop=threading.Event();self.running=True
            title=name.get();self.show("Assistant");self.add_message("user","Run workflow: "+title)
            def work():
                try:answer=workflows.run_workflow(title,steps,settings,self.store,self.stop,self.ask,self.emit)
                except Exception as e:answer="Workflow failed: "+type(e).__name__
                self.events.put(("done",(answer,"",False)))
            self.worker=threading.Thread(target=work,daemon=True);self.worker.start()
        actions=frame(view);actions.pack(fill="x",padx=18,pady=18)
        button(actions,"Save workflow",save).pack(side="left")
        button(actions,"Delete saved",delete).pack(side="left",padx=8)
        button(actions,"Run workflow",run,primary=True).pack(side="right")
    def page_reminders(self):
        self.page_header("Reminders","Local scheduled notifications. SHURAI must be open for on-time alerts; overdue reminders appear on restart.")
        bar=frame(self.body,BG);bar.pack(fill="x",pady=(0,10))
        msg=tk.StringVar();mins=tk.StringVar(value="15");entry(bar,msg,width=33).pack(side="left",ipady=7)
        label(bar,"  in minutes  ",10,MUTED,BG).pack(side="left");entry(bar,mins,width=7).pack(side="left",ipady=7)
        def add():
            try:
                if looks_secret(msg.get()):raise ValueError("Possible secret detected.")
                self.store.reminder(msg.get(),int(mins.get()));self.show("Reminders")
            except ValueError as e:messagebox.showerror("Reminder",str(e))
        button(bar,"Add reminder",add,primary=True).pack(side="left",padx=10)
        f=frame(self.body);f.pack(fill="both",expand=True)
        t=self.tree(f,("ID","Reminder","Due","State"),[(r["id"],r["text"],time.strftime("%d %b %H:%M",time.localtime(r["due"])),r["state"]) for r in self.store.reminders()],[60,370,150,100])
        def cancel():
            sel=t.selection()
            if sel:self.store.cancel_reminder(t.item(sel[0])["values"][0]);self.show("Reminders")
        button(self.body,"Cancel selected",cancel).pack(anchor="e",pady=10)
    def reminder_tick(self):
        due=self.store.due()
        for r in due:
            self.root.bell()
            self.add_message("assistant","Reminder: "+r["text"])
            win=tk.Toplevel(self.root);win.title("SHURAI reminder");win.configure(bg=PANEL)
            label(win,"Reminder",16,ACCENT,PANEL,"bold").pack(padx=20,pady=(18,7))
            label(win,r["text"],12,FG,PANEL,wraplength=430).pack(padx=20,pady=10)
            button(win,"Dismiss",win.destroy,primary=True).pack(pady=(0,18));win.lift()
        if due and self.view=="Reminders":self.show("Reminders")
        self.root.after(3000,self.reminder_tick)
    def page_settings(self):
        self.page_header("Settings","Choose an intelligence provider. Local Ollama is the default and requires no API key.")
        # Settings must remain reachable at the minimum supported window size.
        container=frame(self.body);container.pack(fill="both",expand=True)
        canvas=tk.Canvas(container,bg=PANEL,highlightthickness=0)
        scroll=ttk.Scrollbar(container,orient="vertical",command=canvas.yview)
        scroll.pack(side="right",fill="y");canvas.pack(side="left",fill="both",expand=True)
        canvas.configure(yscrollcommand=scroll.set)
        pane=frame(canvas);window=canvas.create_window((0,0),window=pane,anchor="nw")
        pane.bind("<Configure>",lambda e:canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>",lambda e:canvas.itemconfigure(window,width=e.width))
        provider=tk.StringVar(value=self.settings.provider);local_model=tk.StringVar(value=self.settings.local_model)
        model=tk.StringVar(value=self.settings.model);scope=tk.StringVar(value=self.settings.scope);cost=tk.StringVar(value=str(self.settings.monthly_usd))
        key=tk.StringVar();persist=tk.BooleanVar(value=False);speech=tk.BooleanVar(value=self.settings.speak);memory=tk.BooleanVar(value=self.settings.memory);streaming=tk.BooleanVar(value=self.settings.streaming)
        def section(title,desc):
            label(pane,title,12,ACCENT,weight="bold").pack(anchor="w",padx=20,pady=(12,3))
            label(pane,desc,9,MUTED,wraplength=760,justify="left").pack(anchor="w",padx=20,pady=(0,6))
            r=frame(pane);r.pack(fill="x",padx=20,pady=(0,4));return r
        def check(parent,text,var):return tk.Checkbutton(parent,text=text,variable=var,bg=PANEL,fg=FG,activebackground=PANEL,activeforeground=ACCENT,selectcolor=FIELD,font=(FONT,10),highlightthickness=0)
        r=section("Intelligence provider","ollama = on-device (free usage); commands = no AI model; openai = optional separately billed cloud. Never switches providers automatically.")
        ttk.Combobox(r,textvariable=provider,values=PROVIDERS,state="readonly",width=13).pack(side="left")
        local_box=ttk.Combobox(r,textvariable=local_model,values=list(LOCAL_MODELS),state="readonly",width=27);local_box.pack(side="left",padx=10)
        model_hint=tk.StringVar()
        label(r,textvariable=model_hint,fg=MUTED,wraplength=300,justify="left").pack(side="left")
        def hint(*a):
            info=LOCAL_MODELS.get(local_model.get(),{})
            model_hint.set(f"{info.get('size_gb','?')} GB • "+("text + vision" if info.get("vision") else "text only"))
        local_model.trace_add("write",hint);hint()
        r=section("Optional cloud configuration","Only used when OpenAI is explicitly selected. Existing key is retained unless forgotten.")
        entry(r,key,show="•",width=29).pack(side="left",ipady=6)
        ttk.Combobox(r,textvariable=model,values=list(MODELS),state="readonly",width=20).pack(side="left",padx=6)
        label(r,"USD cap",9,MUTED).pack(side="left");entry(r,cost,width=7).pack(side="left",ipady=5,padx=5)
        controls=frame(pane);controls.pack(fill="x",padx=20)
        check(controls,"Save key to Credential Manager",persist).pack(side="left")
        check(controls,"Stream replies",streaming).pack(side="left",padx=8)
        r=section("Permitted folder","Choose a folder you own. Hidden, linked, system and credential paths remain blocked in both providers.")
        entry(r,scope,width=44).pack(side="left",ipady=6,fill="x",expand=True)
        def browse():
            chosen=filedialog.askdirectory()
            if chosen:scope.set(chosen)
        button(r,"Browse",browse).pack(side="left",padx=8)
        def choose_downloads():
            try:scope.set(str(system.downloads_folder()))
            except (RuntimeError,OSError) as e:messagebox.showwarning("Downloads",str(e))
        button(r,"Downloads",choose_downloads).pack(side="left")
        r=section("Voice & memory","Windows speech stays local. Memory stores only approved non-sensitive preferences.")
        check(r,"Read replies aloud",speech).pack(side="left")
        check(r,"Enable preference memory",memory).pack(side="left",padx=12)
        r=section("Connection & data",f"Local settings and database: {self.data}")
        def clear_key():
            if self.running:return
            try:self.secrets.clear();self.refresh_top();messagebox.showinfo("API","Credential removed from SHURAI.")
            except Exception as e:messagebox.showerror("API",str(e))
        def test_voice():self.speak("SHURAI speech test. The voice system is ready.")
        button(r,"Forget API key",clear_key).pack(side="left")
        button(r,"Test speaker",test_voice).pack(side="left",padx=6)
        def test_api():
            s=self.settings
            if s.provider=="commands":
                messagebox.showinfo("Test provider","Select and save Ollama first.");return
            if s.provider=="openai":
                if not self.secrets.get():
                    messagebox.showinfo("API","Save your API key first.");return
                if not messagebox.askyesno("Test API","Send a billed connection test using saved OpenAI settings?"):return
            self.show("Assistant");self.submit("test API" if s.provider=="openai" else "test local AI")
        button(r,"Test saved provider",test_api).pack(side="left",padx=6)
        def save():
            if self.running or self.capture_busy:messagebox.showinfo("Settings","Stop the current task first.");return
            try:
                selected=str(root_path(scope.get())) if scope.get() else ""
                s=Settings(provider=provider.get(),local_model=local_model.get(),model=model.get(),scope=selected,monthly_usd=float(cost.get()),mode=self.mode.get(),speak=speech.get(),memory=memory.get(),streaming=streaming.get())
                s.validate()
                if key.get() and s.provider=="openai":self.secrets.set(key.get(),persist.get())
                s.save(self.data/"settings.json");self.settings=s;key.set("");self.last_location=None;self.history=[];self.refresh_top();self.status.set("Settings saved")
                tip="Type “test local AI” in Assistant. If the model is missing, Ollama will show the pull command." if s.provider=="ollama" else "Settings saved. Test your chosen provider."
                messagebox.showinfo("Settings",tip)
            except Exception as e:messagebox.showerror("Settings",redact(str(e)))
        button(pane,"Save settings",save,primary=True).pack(anchor="e",padx=20,pady=12)
    def close(self):
        if self.running:
            if not messagebox.askyesno("Exit SHURAI","Stop the active task and exit? Completed actions will remain."):return
            self.emergency();self.root.after(150,self.wait_close);return
        self.voice_stop.set();self.root.destroy()
    def wait_close(self):
        if self.running:self.root.after(150,self.wait_close)
        else:self.root.destroy()

def main():
    root=tk.Tk();App(root);root.mainloop()
