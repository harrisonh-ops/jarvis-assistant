#!/usr/bin/env python3
import speech_recognition as sr
import subprocess
import pyaudio
import numpy as np
from openwakeword.model import Model
import threading
import tkinter as tk
import math
import time
import random
import os
import pygame

WAKE_WORD = "hey_jarvis"
THRESHOLD = 0.5
VOICE_DIR = os.path.expanduser("~/voice-assistant/jarvis")

C_BG      = "#000810"
C_PRIMARY = "#00d4ff"
C_DIM     = "#004466"
C_BRIGHT  = "#80eeff"
C_GLOW    = "#00aacc"
C_MID     = "#003355"
C_DARK    = "#001122"
C_TEXT    = "#00ccee"
C_SUBTEXT = "#005577"

pygame.mixer.init()
oww_model = Model(wakeword_models=[WAKE_WORD], inference_framework="onnx")

def play(filename):
    path = os.path.join(VOICE_DIR, filename)
    if os.path.exists(path):
        try:
            sound = pygame.mixer.Sound(path)
            sound.play()
            while pygame.mixer.get_busy():
                time.sleep(0.05)
        except Exception as e:
            print(f"Audio error: {e}")
    else:
        print(f"Missing: {filename}")

def play_random(filenames):
    play(random.choice(filenames))

LISTENING_ON = [
    "caged_listening_on_0_m.aif","caged_listening_on_1.aif",
    "caged_listening_on_2.aif","caged_listening_on_3.aif",
    "caged_listening_on_4.aif","caged_listening_on_5.aif",
    "caged_listening_on_6.aif","caged_listening_on_7.aif",
    "caged_listening_on_8.aif","caged_listening_on_9.aif",
    "caged_listening_on_10.aif","caged_listening_on_11.aif",
]
LISTENING_OFF = ["caged_listening_off_0.aif","caged_listening_off_2.aif"]
CONFIRM = [
    "caged_confirm_0_m.aif","caged_confirm_1.aif","caged_confirm_2.aif",
    "caged_confirm_3.aif","caged_confirm_4.aif","caged_confirm_5.aif",
    "caged_confirm_6.aif","caged_confirm_7.aif","caged_confirm_8.aif",
    "caged_confirm_9.aif","caged_confirm_10_m.aif","caged_confirm_11.aif",
]
UNAVAILABLE = [
    "caged_unavailable_0.aif","caged_unavailable_1.aif",
    "caged_unavailable_2.aif","caged_unavailable_3.aif",
]
INTROS = ["caged_intro_a.aif","caged_intro_c.aif"]

def jarvis_startup():
    play_random(INTROS)

def jarvis_listening():
    hour = time.localtime().tm_hour
    if random.random() < 0.3:
        if hour < 12:
            play("caged_listening_on_morning.aif")
        elif hour < 18:
            play("caged_listening_on_afternoon.aif")
        else:
            play("caged_listening_on_evening.aif")
    else:
        play_random(LISTENING_ON)

def jarvis_confirm():
    play_random(CONFIRM)

def jarvis_unavailable():
    play_random(UNAVAILABLE)

def jarvis_shutdown():
    play("caged_power_down.aif")

def run_applescript(script):
    try:
        result = subprocess.run(["osascript","-e",script],capture_output=True,text=True)
        return result.stdout.strip()
    except Exception as e:
        return f"Error: {e}"

def get_now_playing():
    try:
        result = subprocess.run(
            ["osascript","-e",'tell application "Music" to get {name, artist} of current track'],
            capture_output=True,text=True)
        raw = result.stdout.strip()
        if raw:
            parts = raw.split(", ",1)
            if len(parts) == 2:
                return parts[0],parts[1]
            return raw,""
        return "No track loaded",""
    except:
        return "No track loaded",""

def control_music(command, app):
    script = None
    if "open" in command or "launch" in command:
        script = 'tell application "Music" to activate'
    elif "pause" in command or "stop" in command:
        script = 'tell application "Music" to pause'
    elif "next" in command or "skip" in command:
        script = 'tell application "Music" to next track'
    elif "previous" in command or "back" in command:
        script = 'tell application "Music" to previous track'
    elif "shuffle" in command:
        script = 'tell application "Music" to set shuffle enabled to true'
    elif "volume up" in command:
        script = 'tell application "Music" to set sound volume to (sound volume + 20)'
    elif "volume down" in command:
        script = 'tell application "Music" to set sound volume to (sound volume - 20)'
    elif "what" in command and "playing" in command:
        play("caged_media_accessing.aif")
        app.update_now_playing()
        return
    elif "playlist" in command:
        name = command.replace("play playlist","").replace("play","").strip()
        script = f'tell application "Music" to play playlist "{name}"'
    elif "play" in command:
        script = 'tell application "Music" to play'
    if script:
        run_applescript(script)
        jarvis_confirm()
        threading.Timer(1.5, app.update_now_playing).start()
    else:
        jarvis_unavailable()

def listen_for_command(app):
    recognizer = sr.Recognizer()
    recognizer.energy_threshold = 300
    with sr.Microphone() as source:
        app.set_state("listening")
        jarvis_listening()
        recognizer.adjust_for_ambient_noise(source, duration=0.5)
        try:
            audio = recognizer.listen(source, timeout=8, phrase_time_limit=6)
            text = recognizer.recognize_google(audio)
            print(f"Command: {text}")
            app.set_log(f'CMD: "{text}"')
            return text.lower()
        except sr.WaitTimeoutError:
            play_random(LISTENING_OFF)
        except sr.UnknownValueError:
            jarvis_unavailable()
        except Exception:
            jarvis_unavailable()
    return None

class JarvisHUD:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("J.A.R.V.I.S")
        self.root.configure(bg=C_BG)
        self.root.attributes("-fullscreen", True)
        self.root.attributes("-topmost", True)
        self.W = self.root.winfo_screenwidth()
        self.H = self.root.winfo_screenheight()
        self.state = "idle"
        self.is_running = True
        self.wave_offset = 0
        self.scan_y = 0
        self.ring_angle = 0
        self.particles = [
            (random.randint(0,self.W),random.randint(0,self.H),random.uniform(0.3,1.2))
            for _ in range(60)
        ]
        self.log_lines = ["SYSTEM INITIALISED","ALL SYSTEMS NOMINAL","AWAITING COMMAND"]
        self._build_ui()
        self._animate()
        self._start_listener()
        self._schedule_now_playing()
        self.root.bind("<Escape>", lambda e: self._quit())

    def _build_ui(self):
        cx = self.W // 2
        cy = self.H // 2
        self.canvas = tk.Canvas(self.root,width=self.W,height=self.H,bg=C_BG,highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH,expand=True)
        self.status_var = tk.StringVar(value="STANDBY")
        tk.Label(self.root,textvariable=self.status_var,bg=C_BG,fg=C_PRIMARY,font=("Courier",16,"bold")).place(x=cx,y=cy+185,anchor=tk.CENTER)
        self.song_var = tk.StringVar(value="NO TRACK LOADED")
        tk.Label(self.root,textvariable=self.song_var,bg=C_BG,fg=C_BRIGHT,font=("Courier",13,"bold")).place(x=cx,y=cy+218,anchor=tk.CENTER)
        self.artist_var = tk.StringVar(value="")
        tk.Label(self.root,textvariable=self.artist_var,bg=C_BG,fg=C_GLOW,font=("Courier",11)).place(x=cx,y=cy+243,anchor=tk.CENTER)
        self.log_var = tk.StringVar(value="> AWAITING COMMAND")
        tk.Label(self.root,textvariable=self.log_var,bg=C_BG,fg=C_DIM,font=("Courier",10)).place(x=30,y=self.H-80)
        tk.Label(self.root,text="J.A.R.V.I.S",bg=C_BG,fg=C_PRIMARY,font=("Courier",22,"bold")).place(x=30,y=20)
        tk.Label(self.root,text="JUST A RATHER VERY INTELLIGENT SYSTEM",bg=C_BG,fg=C_SUBTEXT,font=("Courier",9)).place(x=30,y=54)
        tk.Label(self.root,text="SYS: ONLINE  |  AUDIO: ACTIVE  |  MUSIC: READY",bg=C_BG,fg=C_SUBTEXT,font=("Courier",9)).place(x=self.W-20,y=30,anchor=tk.NE)
        btn_y = self.H - 50
        btn_cfg = dict(bg=C_DARK,fg=C_TEXT,font=("Courier",12),bd=0,cursor="hand2",relief=tk.FLAT,activebackground=C_MID,activeforeground=C_BRIGHT,padx=10,pady=5)
        buttons = [("PREV",self._prev),("PLAY/PAUSE",self._toggle_play),("NEXT",self._next),("SHUFFLE",self._shuffle)]
        total = len(buttons) * 155
        sx = cx - total // 2
        for i,(label,cmd) in enumerate(buttons):
            tk.Button(self.root,text=label,command=cmd,**btn_cfg).place(x=sx+i*155,y=btn_y,width=145,height=34)
        tk.Label(self.root,text="[ ESC TO EXIT ]",bg=C_BG,fg=C_SUBTEXT,font=("Courier",9)).place(x=self.W-20,y=self.H-20,anchor=tk.SE)
        ww = WAKE_WORD.replace("_"," ").upper()
        tk.Label(self.root,text=f"WAKE WORD: {ww}",bg=C_BG,fg=C_SUBTEXT,font=("Courier",9)).place(x=20,y=self.H-20,anchor=tk.SW)

    def _animate(self):
        if not self.is_running:
            return
        self.canvas.delete("all")
        cx,cy = self.W//2,self.H//2
        self._draw_grid()
        self._draw_scanline()
        self._draw_particles()
        self._draw_corners()
        self._draw_side_panels(cx,cy)
        self._draw_rings(cx,cy)
        self._draw_arc_reactor(cx,cy)
        if self.state == "listening":
            self._draw_waveform(cx,cy)
        elif self.state == "wake":
            self._draw_wake_burst(cx,cy)
        self.wave_offset += 0.07
        self.ring_angle += 1.2
        self.scan_y = (self.scan_y + 2) % self.H
        self.root.after(33,self._animate)

    def _draw_grid(self):
        for y in range(0,self.H,40):
            color = C_DIM if y%120==0 else "#001825"
            self.canvas.create_line(0,y,self.W,y,fill=color,width=1)
        for x in range(0,self.W,40):
            color = C_DIM if x%120==0 else "#001825"
            self.canvas.create_line(x,0,x,self.H,fill=color,width=1)

    def _draw_scanline(self):
        self.canvas.create_rectangle(0,self.scan_y,self.W,self.scan_y+2,fill="#002233",outline="")
        self.canvas.create_rectangle(0,self.scan_y,self.W,self.scan_y+1,fill=C_DIM,outline="")

    def _draw_particles(self):
        new = []
        for x,y,s in self.particles:
            y = (y-0.5)%self.H
            self.canvas.create_oval(x-s,y-s,x+s,y+s,fill=C_DIM,outline="")
            new.append((x,y,s))
        self.particles = new

    def _draw_corners(self):
        L,T = 35,2
        for (x,y),(dx,dy) in [((0,0),(1,1)),((self.W,0),(-1,1)),((0,self.H),(1,-1)),((self.W,self.H),(-1,-1))]:
            self.canvas.create_line(x,y,x+dx*L,y,fill=C_PRIMARY,width=T)
            self.canvas.create_line(x,y,x,y+dy*L,fill=C_PRIMARY,width=T)

    def _draw_side_panels(self,cx,cy):
        lx,pw,ph = 40,210,380
        self.canvas.create_rectangle(lx,cy-ph//2,lx+pw,cy+ph//2,outline=C_DIM,width=1,fill=C_DARK)
        self.canvas.create_text(lx+8,cy-ph//2+10,text="// SYSTEM LOG",fill=C_DIM,font=("Courier",8),anchor=tk.W)
        for i,line in enumerate(self.log_lines[-10:]):
            color = C_PRIMARY if i==len(self.log_lines[-10:])-1 else C_SUBTEXT
            self.canvas.create_text(lx+8,cy-ph//2+28+i*28,text=line,fill=color,font=("Courier",8),anchor=tk.W)
        rx = self.W-250
        self.canvas.create_rectangle(rx,cy-ph//2,rx+210,cy+ph//2,outline=C_DIM,width=1,fill=C_DARK)
        self.canvas.create_text(rx+8,cy-ph//2+10,text="// SYSTEM STATUS",fill=C_DIM,font=("Courier",8),anchor=tk.W)
        stats = ["AUDIO: ACTIVE","WAKE WORD: ARMED","SPEECH REC: ONLINE",f"STATE: {self.state.upper()}","MUSIC API: CONNECTED","VOICE: CAGED PACK","WAKE MODEL: OWW","THRESHOLD: 0.5"]
        for i,s in enumerate(stats):
            self.canvas.create_text(rx+8,cy-ph//2+28+i*30,text=s,fill=C_SUBTEXT,font=("Courier",8),anchor=tk.W)

    def _draw_rings(self,cx,cy):
        ring_defs = [(165,1,C_DIM,0),(145,1,C_DIM,0),(125,2,C_GLOW,self.ring_angle),(105,1,C_DIM,-self.ring_angle*1.5),(85,2,C_PRIMARY,self.ring_angle*0.7),(65,1,C_DIM,0)]
        for r,w,color,angle in ring_defs:
            self.canvas.create_oval(cx-r,cy-r,cx+r,cy+r,outline=color,width=w)
            if angle != 0:
                for tick in range(0,360,45):
                    a = math.radians(tick+angle)
                    x1 = cx+(r-5)*math.cos(a)
                    y1 = cy+(r-5)*math.sin(a)
                    x2 = cx+(r+5)*math.cos(a)
                    y2 = cy+(r+5)*math.sin(a)
                    self.canvas.create_line(x1,y1,x2,y2,fill=color,width=w)
        r_out = 175
        for i in range(36):
            color = C_PRIMARY if i%3==0 else C_DIM
            self.canvas.create_arc(cx-r_out,cy-r_out,cx+r_out,cy+r_out,start=i*10+self.ring_angle*0.3,extent=7,style=tk.ARC,outline=color,width=2)

    def _draw_arc_reactor(self,cx,cy):
        for r in range(40,18,-5):
            self.canvas.create_oval(cx-r,cy-r,cx+r,cy+r,fill=C_DARK,outline=C_DIM,width=1)
        self.canvas.create_oval(cx-22,cy-22,cx+22,cy+22,fill=C_PRIMARY,outline=C_BRIGHT,width=2)
        for i in range(3):
            a = math.radians(i*120+self.ring_angle*2)
            pts = []
            for da in [0,2.1,4.2]:
                aa = a+da
                pts.extend([cx+18*math.cos(aa),cy+18*math.sin(aa)])
            self.canvas.create_polygon(pts,fill=C_DARK,outline=C_BRIGHT,width=1)
        self.canvas.create_oval(cx-5,cy-5,cx+5,cy+5,fill=C_BRIGHT,outline="")

    def _draw_waveform(self,cx,cy):
        bars,spacing = 28,14
        sx = cx-(bars*spacing)//2
        for i in range(bars):
            x = sx+i*spacing
            h = 12+abs(math.sin(self.wave_offset+i*0.35))*55
            color = C_BRIGHT if i%4==0 else C_PRIMARY if i%2==0 else C_GLOW
            self.canvas.create_rectangle(x,cy+178-h,x+10,cy+178+h,fill=color,outline="")

    def _draw_wake_burst(self,cx,cy):
        for i in range(5):
            r = 165+i*20+(self.wave_offset*15%40)
            color = C_PRIMARY if i%2==0 else C_BRIGHT
            self.canvas.create_oval(cx-r,cy-r,cx+r,cy+r,outline=color,width=max(1,3-i))

    def set_state(self,state):
        self.state = state
        msgs = {"idle":"STANDBY","wake":"WAKE WORD DETECTED","listening":"LISTENING...","processing":"PROCESSING..."}
        self.status_var.set(msgs.get(state,state.upper()))

    def set_log(self,msg):
        self.log_lines.append(msg.upper())
        if len(self.log_lines) > 20:
            self.log_lines.pop(0)
        self.log_var.set(f"> {msg.upper()}")
        self.state = "processing"

    def update_now_playing(self):
        title,artist = get_now_playing()
        self.song_var.set(title.upper())
        self.artist_var.set(artist.upper() if artist else "")

    def _schedule_now_playing(self):
        self.update_now_playing()
        self.root.after(10000,self._schedule_now_playing)

    def _toggle_play(self):
        run_applescript('tell application "Music" to playpause')
        threading.Timer(0.5,self.update_now_playing).start()

    def _next(self):
        run_applescript('tell application "Music" to next track')
        threading.Timer(1.5,self.update_now_playing).start()

    def _prev(self):
        run_applescript('tell application "Music" to previous track')
        threading.Timer(1.5,self.update_now_playing).start()

    def _shuffle(self):
        run_applescript('tell application "Music" to set shuffle enabled to true')
        jarvis_confirm()

    def _quit(self):
        self.is_running = False
        threading.Thread(target=jarvis_shutdown,daemon=True).start()
        time.sleep(1.5)
        self.root.destroy()

    def _start_listener(self):
        threading.Thread(target=self._run_listener,daemon=True).start()

    def _run_listener(self):
        pa = pyaudio.PyAudio()
        stream = pa.open(rate=16000,channels=1,format=pyaudio.paInt16,input=True,frames_per_buffer=1280)
        print("J.A.R.V.I.S online...")
        jarvis_startup()
        try:
            while self.is_running:
                raw = stream.read(1280,exception_on_overflow=False)
                audio_data = np.frombuffer(raw,dtype=np.int16)
                prediction = oww_model.predict(audio_data)
                score = prediction.get(WAKE_WORD,0)
                if score > THRESHOLD:
                    oww_model.reset()
                    self.root.after(0,lambda: self.set_state("wake"))
                    self.root.after(0,lambda: self.set_log("WAKE WORD DETECTED"))
                    time.sleep(0.3)
                    command = listen_for_command(self)
                    if command:
                        self.root.after(0,lambda: self.set_state("processing"))
                        control_music(command,self)
                    self.root.after(0,lambda: self.set_state("idle"))
                    self.root.after(0,lambda: self.set_log("AWAITING COMMAND"))
        finally:
            stream.close()
            pa.terminate()

    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    app = JarvisHUD()
    app.run()
