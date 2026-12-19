# -*- coding: utf-8 -*-
"""
Spazio di frenata e distanza di sicurezza - Educazione Civica
Applicazione desktop didattica (Python 3 + tkinter, nessuna dipendenza esterna).

Avvio:  python app.py
Build:  vedi build_exe.bat / README.md
"""
from __future__ import annotations

import math
import os
import random
import sys
import time
import tkinter as tk
from tkinter import ttk
import tkinter.font as tkfont

import physics as ph

APP_TITLE = "Spazio di frenata e distanza di sicurezza - Educazione Civica"
FOOTER = "Valori indicativi a scopo didattico; non sostituiscono il Codice della Strada."

# Colori
COL_REAZIONE = "#f5a623"
COL_FRENATA = "#d64541"
COL_OK = "#2e8b57"
COL_LIMITE = "#d98e04"
COL_KO = "#c0392b"
COL_TESTO = "#1f2933"

COLORI_STRADA = {
    "Asciutto": ("#565c63", "#f2f2f2"),
    "Bagnato / Pioggia": ("#3b4651", "#c9d6df"),
    "Neve": ("#d5dde2", "#8a98a3"),
    "Ghiaccio": ("#b7e3f4", "#6fa8c4"),
}

DEF_VELOCITA = 90
DEF_DISTANZA = 80
DEF_COND = list(ph.CONDIZIONI)[0]
DEF_STRADA = list(ph.STRADE)[0]
DEF_VEICOLO = list(ph.VEICOLI)[0]


def resource_path(rel: str) -> str:
    """Percorso di una risorsa, valido sia da sorgente sia dentro l'eseguibile PyInstaller."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)


def fmt(x: float, d: int = 1) -> str:
    """Numero con la virgola decimale all'italiana."""
    return f"{x:.{d}f}".replace(".", ",")


def passo_righello(lunghezza: float) -> int:
    for p in (5, 10, 20, 25, 50, 100):
        if lunghezza / p <= 11:
            return p
    return 100


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1140x800")
        self.minsize(1000, 700)
        try:
            ico = resource_path("icona.ico")
            if os.path.exists(ico) and sys.platform.startswith("win"):
                self.iconbitmap(ico)
        except Exception:
            pass

        base = tkfont.nametofont("TkDefaultFont")
        self.fam = base.actual("family")
        self.f_norm = (self.fam, 10)
        self.f_bold = (self.fam, 10, "bold")
        self.f_big = (self.fam, 13, "bold")
        self.f_title = (self.fam, 15, "bold")

        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TNotebook.Tab", padding=(16, 8), font=self.f_bold)
        style.configure("TLabelframe.Label", font=self.f_bold)
        self.bg = style.lookup("TFrame", "background") or "#dcdad5"

        # stato
        self.res: ph.Risultato | None = None
        self.frame_state: dict = {"mode": "idle", "x": 0.0}
        self.anim_job = None
        self.anim_t0 = 0.0
        self.anim_scale = 1.0

        # quiz
        self.q_list: list[dict] = []
        self.q_idx = 0
        self.q_score = 0
        self.q_answered = False

        self._build_ui()
        self.on_change()

    # ------------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        head = tk.Frame(self, bg="#16324f")
        head.pack(fill="x")
        tk.Label(head, text="Spazio di frenata, reazione e distanza di sicurezza",
                 bg="#16324f", fg="white", font=self.f_title, anchor="w"
                 ).pack(side="left", padx=14, pady=8)
        tk.Label(head, text="Educazione Civica", bg="#16324f", fg="#9fc5e8",
                 font=self.f_norm).pack(side="right", padx=14)

        foot = tk.Label(self, text=FOOTER, bg="#eef2f5", fg="#52606d",
                        font=(self.fam, 9, "italic"), pady=5)
        foot.pack(side="bottom", fill="x")

        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=8, pady=8)

        self.tab_sim = ttk.Frame(self.nb)
        self.tab_quiz = ttk.Frame(self.nb)
        self.tab_teo = ttk.Frame(self.nb)
        self.nb.add(self.tab_sim, text="  Simulatore  ")
        self.nb.add(self.tab_quiz, text="  Quiz / Verifica  ")
        self.nb.add(self.tab_teo, text="  Formule e teoria  ")

        self._build_sim()
        self._build_quiz()
        self._build_teoria()
        self.nb.bind("<<NotebookTabChanged>>", lambda e: self.draw_graph())

    # ---------------------------------------------------------- Simulatore
    def _build_sim(self) -> None:
        t = self.tab_sim
        t.columnconfigure(0, weight=1)
        t.rowconfigure(0, weight=1)

        self.cv = tk.Canvas(t, bg="#e8f1f8", height=300, highlightthickness=1,
                            highlightbackground="#b8c4ce")
        self.cv.grid(row=0, column=0, sticky="nsew", padx=6, pady=(6, 4))
        self.cv.bind("<Configure>", lambda e: self.draw_scene())

        bottom = ttk.Frame(t)
        bottom.grid(row=1, column=0, sticky="ew", padx=6, pady=(0, 6))
        bottom.columnconfigure(0, weight=3)
        bottom.columnconfigure(1, weight=2)

        # --- controlli
        ctl = ttk.LabelFrame(bottom, text=" Parametri ")
        ctl.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        ctl.columnconfigure(1, weight=1)

        self.var_v = tk.IntVar(value=DEF_VELOCITA)
        self.var_d = tk.IntVar(value=DEF_DISTANZA)

        ttk.Label(ctl, text="Velocità", font=self.f_bold).grid(row=0, column=0, sticky="w", padx=8, pady=(8, 0))
        self.lbl_v = ttk.Label(ctl, text="", font=self.f_norm)
        self.lbl_v.grid(row=0, column=2, sticky="e", padx=8, pady=(8, 0))
        tk.Scale(ctl, from_=10, to=150, orient="horizontal", variable=self.var_v,
                 showvalue=False, resolution=1, command=lambda _v: self.on_change(),
                 length=300, sliderlength=22
                 ).grid(row=0, column=1, sticky="ew", pady=(4, 0))

        ttk.Label(ctl, text="Distanza ostacolo", font=self.f_bold).grid(row=1, column=0, sticky="w", padx=8)
        self.lbl_d = ttk.Label(ctl, text="", font=self.f_norm)
        self.lbl_d.grid(row=1, column=2, sticky="e", padx=8)
        tk.Scale(ctl, from_=10, to=180, orient="horizontal", variable=self.var_d,
                 showvalue=False, resolution=1, command=lambda _v: self.on_change(),
                 length=300, sliderlength=22
                 ).grid(row=1, column=1, sticky="ew")

        self.cb_cond = self._combo(ctl, 2, "Condizioni psicofisiche", list(ph.CONDIZIONI), DEF_COND)
        self.cb_strada = self._combo(ctl, 3, "Strada", list(ph.STRADE), DEF_STRADA)
        self.cb_veic = self._combo(ctl, 4, "Veicolo", list(ph.VEICOLI), DEF_VEICOLO)

        self.lbl_info = ttk.Label(ctl, text="", font=(self.fam, 9), foreground="#52606d", wraplength=520, justify="left")
        self.lbl_info.grid(row=5, column=0, columnspan=3, sticky="w", padx=8, pady=(4, 2))

        btns = ttk.Frame(ctl)
        btns.grid(row=6, column=0, columnspan=3, sticky="ew", padx=8, pady=(4, 10))
        self.btn_sim = tk.Button(btns, text="▶  Simula imprevisto", command=self.start_sim,
                                 bg="#d64541", fg="white", activebackground="#b8322e",
                                 activeforeground="white", font=self.f_bold, relief="flat",
                                 padx=16, pady=6, cursor="hand2")
        self.btn_sim.pack(side="left")
        tk.Button(btns, text="↺  Reset", command=self.reset, font=self.f_bold, relief="flat",
                  bg="#d9e2ec", activebackground="#bcccdc", padx=16, pady=6, cursor="hand2"
                  ).pack(side="left", padx=8)

        # --- KPI
        kp = ttk.LabelFrame(bottom, text=" Risultati ")
        kp.grid(row=0, column=1, sticky="nsew")
        kp.columnconfigure(1, weight=1)
        self.kpi: dict[str, tk.Label] = {}
        righe = [
            ("sr", "Spazio di reazione"),
            ("sf", "Spazio di frenata"),
            ("sa", "Spazio di arresto"),
            ("td", "Tempo disponibile per reagire"),
            ("mg", "Margine dall'ostacolo"),
            ("ds", "Distanza di sicurezza (2 s)"),
            ("vi", "Velocità residua all'impatto"),
        ]
        for i, (k, nome) in enumerate(righe):
            tk.Label(kp, text=nome, font=self.f_norm, anchor="w", fg=COL_TESTO, bg=self.bg
                     ).grid(row=i, column=0, sticky="w", padx=(10, 6), pady=2)
            lab = tk.Label(kp, text="-", font=self.f_big, anchor="e", fg=COL_TESTO, bg=self.bg)
            lab.grid(row=i, column=1, sticky="e", padx=(6, 10), pady=2)
            self.kpi[k] = lab
        self.lbl_esito = tk.Label(kp, text="-", font=(self.fam, 16, "bold"), fg="white", pady=6)
        self.lbl_esito.grid(row=len(righe), column=0, columnspan=2, sticky="ew", padx=10, pady=(6, 10))

    def _combo(self, parent, row, label, values, default) -> ttk.Combobox:
        ttk.Label(parent, text=label, font=self.f_bold).grid(row=row, column=0, sticky="w", padx=8, pady=3)
        cb = ttk.Combobox(parent, values=values, state="readonly", font=self.f_norm)
        cb.set(default)
        cb.grid(row=row, column=1, columnspan=2, sticky="ew", padx=(0, 8), pady=3)
        cb.bind("<<ComboboxSelected>>", lambda e: self.on_change())
        return cb

    # ------------------------------------------------------- Calcolo / KPI
    def parametri(self) -> tuple[float, float, float, float, float]:
        tr = ph.CONDIZIONI[self.cb_cond.get()][0]
        mu = ph.STRADE[self.cb_strada.get()][0]
        fv = ph.VEICOLI[self.cb_veic.get()][0]
        return float(self.var_v.get()), float(self.var_d.get()), tr, mu, fv

    def on_change(self) -> None:
        self.stop_anim()
        v, d, tr, mu, fv = self.parametri()
        self.res = r = ph.calcola(v, d, tr, mu, fv)

        self.lbl_v.config(text=f"{int(v)} km/h  =  {fmt(r.v_ms, 1)} m/s")
        self.lbl_d.config(text=f"{int(d)} m")
        self.lbl_info.config(
            text=f"Tempo di reazione {fmt(tr, 1)} s · aderenza μ = {fmt(mu, 2)} · "
                 f"decelerazione effettiva ≈ {fmt(r.decel, 1)} m/s² · "
                 f"{ph.CONDIZIONI[self.cb_cond.get()][1]}.")

        self.kpi["sr"].config(text=f"{fmt(r.s_reazione)} m", fg=COL_TESTO)
        self.kpi["sf"].config(text=f"{fmt(r.s_frenata)} m", fg=COL_TESTO)
        self.kpi["sa"].config(text=f"{fmt(r.s_arresto)} m", fg=COL_TESTO)
        td = max(0.0, r.t_disponibile)
        self.kpi["td"].config(text=f"{fmt(td, 2)} s  (serve {fmt(r.t_reazione, 1)} s)",
                              fg=COL_OK if r.t_disponibile >= r.t_reazione else COL_KO)
        if r.margine >= 0:
            self.kpi["mg"].config(text=f"+{fmt(r.margine)} m", fg=COL_OK if r.esito == "Sicuro" else COL_LIMITE)
        else:
            self.kpi["mg"].config(text=f"{fmt(r.margine)} m", fg=COL_KO)
        self.kpi["ds"].config(text=f"{fmt(r.dist_2s, 0)} m", fg=COL_TESTO)
        if r.esito == "Impatto":
            self.kpi["vi"].config(text=f"{fmt(r.v_impatto_kmh, 0)} km/h", fg=COL_KO)
        else:
            self.kpi["vi"].config(text="nessun impatto", fg=COL_OK)
        col = {"Sicuro": COL_OK, "Limite": COL_LIMITE, "Impatto": COL_KO}[r.esito]
        txt = {"Sicuro": "ESITO: SICURO", "Limite": "ESITO: AL LIMITE", "Impatto": "ESITO: IMPATTO"}[r.esito]
        self.lbl_esito.config(text=txt, bg=col)

        self.frame_state = {"mode": "idle", "x": 0.0}
        self.draw_scene()
        self.draw_graph()

    def reset(self) -> None:
        self.stop_anim()
        self.var_v.set(DEF_VELOCITA)
        self.var_d.set(DEF_DISTANZA)
        self.cb_cond.set(DEF_COND)
        self.cb_strada.set(DEF_STRADA)
        self.cb_veic.set(DEF_VEICOLO)
        self.on_change()

    # ------------------------------------------------------------ Animazione
    def start_sim(self) -> None:
        self.stop_anim()
        r = self.res
        total = ph.durata_totale(r)
        self.anim_scale = max(1.0, total / 9.0)
        self.anim_t0 = time.perf_counter()
        self.btn_sim.config(state="disabled")
        self._tick()

    def stop_anim(self) -> None:
        if self.anim_job is not None:
            try:
                self.after_cancel(self.anim_job)
            except Exception:
                pass
            self.anim_job = None
        if hasattr(self, "btn_sim"):
            self.btn_sim.config(state="normal")

    def _tick(self) -> None:
        r = self.res
        t = (time.perf_counter() - self.anim_t0) * self.anim_scale
        x, v, fase = ph.posizione_e_velocita(r, t)
        if r.esito == "Impatto" and x >= r.distanza:
            self.frame_state = {"mode": "crash", "x": r.distanza, "v": r.v_impatto_kmh, "t": t}
            self.draw_scene()
            self.anim_job = None
            self.btn_sim.config(state="normal")
            return
        if fase == "fermo":
            self.frame_state = {"mode": "stop", "x": r.s_arresto, "v": 0.0, "t": t}
            self.draw_scene()
            self.anim_job = None
            self.btn_sim.config(state="normal")
            return
        self.frame_state = {"mode": "run", "x": x, "v": ph.ms_to_kmh(v), "fase": fase, "t": t}
        self.draw_scene()
        self.anim_job = self.after(20, self._tick)

    # --------------------------------------------------------------- Grafica
    def _car(self, c: tk.Canvas, front: float, yc: float, length: float, h: float,
             body: str, brake_on: bool = False) -> None:
        x0, x1 = front - length, front
        y0, y1 = yc - h / 2, yc + h / 2
        c.create_rectangle(x0, y0 + h * 0.28, x1, y1 - h * 0.08, fill=body, outline="#1b1b1b", width=1)
        c.create_polygon(x0 + length * 0.18, y0 + h * 0.28, x0 + length * 0.30, y0,
                         x0 + length * 0.70, y0, x0 + length * 0.86, y0 + h * 0.28,
                         fill="#cfe9f7", outline="#1b1b1b")
        wr = h * 0.17
        for fx in (0.22, 0.80):
            cx = x0 + length * fx
            c.create_oval(cx - wr, y1 - h * 0.08 - wr, cx + wr, y1 - h * 0.08 + wr,
                          fill="#222", outline="#000")
        c.create_rectangle(x1 - 4, y0 + h * 0.42, x1, y0 + h * 0.58, fill="#ffe680", outline="")
        c.create_rectangle(x0, y0 + h * 0.42, x0 + 4, y0 + h * 0.62,
                           fill="#ff2a2a" if brake_on else "#7a1b1b", outline="")

    def draw_scene(self) -> None:
        r = self.res
        if r is None:
            return
        st = self.frame_state
        c = self.cv
        W = max(c.winfo_width(), 560)
        H = max(c.winfo_height(), 240)
        c.delete("all")
        pad = 38
        world = max(r.distanza, r.s_arresto) + 14
        pl, pr = 110, 80  # spazio a sinistra/destra per la lunghezza delle auto
        sc = (W - pl - pr) / world

        def X(m: float) -> float:
            return pl + m * sc

        # sfondo
        c.create_rectangle(0, 0, W, H, fill="#e8f1f8", outline="")

        # strada
        road, lane = COLORI_STRADA[self.cb_strada.get()]
        ry0, ry1 = H * 0.20, H * 0.50
        c.create_rectangle(0, ry0, W, ry1, fill=road, outline="")
        c.create_line(0, ry0, W, ry0, fill="#222", width=2)
        c.create_line(0, ry1, W, ry1, fill="#222", width=2)
        ym = (ry0 + ry1) / 2
        xx = 0
        while xx < W:
            c.create_line(xx, ym, xx + 18, ym, fill=lane, width=2)
            xx += 36
        yc = ym
        ch = min((ry1 - ry0) * 0.62, 38)
        clen = max(ph.LUNGHEZZA_AUTO * sc, ch * 2.1)

        # ostacolo
        ox = X(r.distanza)
        self._car(c, ox + clen, yc, clen, ch, "#5d6d7e", brake_on=True)
        c.create_line(ox, ry0 - 16, ox, H * 0.78, fill="#7b1f1f", dash=(5, 3), width=2)
        c.create_text(ox, ry0 - 22, text=f"Ostacolo / coda a {int(r.distanza)} m", fill="#7b1f1f",
                      font=self.f_bold, anchor="s")

        # punto dell'imprevisto
        c.create_line(X(0), ry0 - 16, X(0), H * 0.78, fill="#1f6f43", dash=(5, 3), width=2)
        c.create_text(X(0) - 6, ry0 - 22, text="0 m: imprevisto", fill="#1f6f43", font=self.f_bold, anchor="sw")

        # barre dei segmenti
        by0, by1 = H * 0.60, H * 0.60 + 24
        c.create_rectangle(X(0), by0, X(r.s_reazione), by1, fill=COL_REAZIONE, outline="#8a5a00")
        c.create_rectangle(X(r.s_reazione), by0, X(r.s_arresto), by1, fill=COL_FRENATA, outline="#7b1f1f")
        if (X(r.s_reazione) - X(0)) > 90:
            c.create_text((X(0) + X(r.s_reazione)) / 2, (by0 + by1) / 2,
                          text=f"Reazione {fmt(r.s_reazione)} m", font=(self.fam, 9, "bold"))
        if (X(r.s_arresto) - X(r.s_reazione)) > 90:
            c.create_text((X(r.s_reazione) + X(r.s_arresto)) / 2, (by0 + by1) / 2,
                          text=f"Frenata {fmt(r.s_frenata)} m", font=(self.fam, 9, "bold"), fill="white")
        if r.margine >= 0:
            c.create_rectangle(X(r.s_arresto), by0, X(r.distanza), by1, fill="#a8e0bd", outline=COL_OK)
            if (X(r.distanza) - X(r.s_arresto)) > 70:
                c.create_text((X(r.s_arresto) + X(r.distanza)) / 2, (by0 + by1) / 2,
                              text=f"margine {fmt(r.margine)} m", font=(self.fam, 9, "bold"), fill="#14532d")
        else:
            c.create_rectangle(X(r.distanza), by0, X(r.s_arresto), by1, fill="#4a0d0d", outline="#4a0d0d")
            c.create_text((X(r.distanza) + X(r.s_arresto)) / 2, by1 + 12,
                          text=f"{fmt(-r.margine)} m oltre l'ostacolo", font=(self.fam, 9, "bold"), fill="#7b1f1f")

        # righello
        yr = H * 0.80
        c.create_line(X(0), yr, X(world), yr, fill="#52606d")
        step = passo_righello(world)
        m = 0
        while m <= world:
            c.create_line(X(m), yr - 4, X(m), yr + 4, fill="#52606d")
            c.create_text(X(m), yr + 6, text=f"{m}", anchor="n", font=(self.fam, 8), fill="#52606d")
            m += step
        c.create_text(X(world), yr + 18, text="metri", anchor="ne", font=(self.fam, 8), fill="#52606d")

        # legenda
        lx, ly = pad, H - 12
        for col, nome in ((COL_REAZIONE, "Spazio di reazione"), (COL_FRENATA, "Spazio di frenata"),
                          ("#a8e0bd", "Margine di sicurezza")):
            c.create_rectangle(lx, ly - 6, lx + 12, ly + 6, fill=col, outline="#444")
            c.create_text(lx + 17, ly, text=nome, anchor="w", font=(self.fam, 9))
            lx += 20 + len(nome) * 7 + 18

        # auto del guidatore
        x_m = st.get("x", 0.0)
        frenando = st["mode"] == "run" and st.get("fase") == "frenata" or st["mode"] in ("stop", "crash")
        self._car(c, X(x_m), yc, clen, ch, "#2f80ed", brake_on=frenando)

        # HUD
        hud_y = 12
        if st["mode"] == "idle":
            c.create_text(pad, hud_y, anchor="nw", font=self.f_bold, fill=COL_TESTO,
                          text=f"{self.cb_strada.get()} · {self.cb_cond.get()} · {int(r.v_kmh)} km/h")
            c.create_text(W - pad, hud_y, anchor="ne", font=(self.fam, 9), fill="#52606d",
                          text="Premi «Simula imprevisto» per vedere la scena")
        else:
            fase = {"run": "Reazione" if st.get("fase") == "reazione" else "Frenata",
                    "stop": "Fermo", "crash": "IMPATTO"}[st["mode"]]
            c.create_text(pad, hud_y, anchor="nw", font=self.f_bold, fill=COL_TESTO,
                          text=f"Fase: {fase}   ·   velocità {fmt(st.get('v', 0), 0)} km/h   ·   "
                               f"spazio percorso {fmt(x_m)} m")
            c.create_text(W - pad, hud_y, anchor="ne", font=(self.fam, 9), fill="#52606d",
                          text=f"t = {fmt(st.get('t', 0), 1)} s (simulazione ×{fmt(self.anim_scale, 1)})")

        if st["mode"] == "crash":
            cx, cy = ox, yc
            pts = []
            for i in range(16):
                ang = math.pi * i / 8
                rad = 30 if i % 2 == 0 else 14
                pts += [cx + rad * math.cos(ang), cy + rad * math.sin(ang)]
            c.create_polygon(pts, fill="#ffd400", outline="#d64541", width=2)
            c.create_text(cx, ry1 + 10, text=f"IMPATTO a {fmt(st['v'], 0)} km/h", fill=COL_KO,
                          font=(self.fam, 13, "bold"), anchor="n")
        elif st["mode"] == "stop":
            c.create_text(X(x_m) - clen / 2, ry1 + 10, anchor="n", font=(self.fam, 12, "bold"),
                          fill=COL_OK if r.esito == "Sicuro" else COL_LIMITE,
                          text=f"Fermo a {fmt(r.margine)} m dall'ostacolo")

    # -------------------------------------------------------------------- Quiz
    def _build_quiz(self) -> None:
        t = self.tab_quiz
        t.columnconfigure(0, weight=1)
        wrap = ttk.Frame(t)
        wrap.pack(fill="both", expand=True, padx=30, pady=20)

        self.lbl_qhead = tk.Label(wrap, text="Verifica le tue conoscenze", font=self.f_title, anchor="w", fg=COL_TESTO, bg=self.bg)
        self.lbl_qhead.pack(fill="x")
        self.lbl_qscore = tk.Label(wrap, text="", font=self.f_norm, anchor="w", fg="#52606d", bg=self.bg)
        self.lbl_qscore.pack(fill="x", pady=(0, 10))

        card = tk.Frame(wrap, bg="white", highlightthickness=1, highlightbackground="#cbd2d9")
        card.pack(fill="x")
        self.lbl_qtext = tk.Label(card, text="", font=(self.fam, 12), bg="white", fg=COL_TESTO,
                                  justify="left", anchor="w", wraplength=900)
        self.lbl_qtext.pack(fill="x", padx=18, pady=(16, 8))
        self.lbl_qask = tk.Label(card, text="", font=(self.fam, 13, "bold"), bg="white", fg="#16324f",
                                 justify="left", anchor="w", wraplength=900)
        self.lbl_qask.pack(fill="x", padx=18, pady=(0, 14))
        card.bind("<Configure>", lambda e: (self.lbl_qtext.config(wraplength=e.width - 40),
                                            self.lbl_qask.config(wraplength=e.width - 40)))

        brow = ttk.Frame(wrap)
        brow.pack(fill="x", pady=14)
        self.btn_si = tk.Button(brow, text="Sì, si ferma in tempo", command=lambda: self.q_answer(True),
                                bg="#2e8b57", fg="white", activebackground="#226b43", activeforeground="white",
                                font=self.f_big, relief="flat", padx=20, pady=10, cursor="hand2")
        self.btn_no = tk.Button(brow, text="No, c'è un impatto", command=lambda: self.q_answer(False),
                                bg="#c0392b", fg="white", activebackground="#962d22", activeforeground="white",
                                font=self.f_big, relief="flat", padx=20, pady=10, cursor="hand2")
        self.btn_si.pack(side="left")
        self.btn_no.pack(side="left", padx=12)

        self.lbl_fb = tk.Label(wrap, text="", font=(self.fam, 12, "bold"), anchor="w", justify="left", bg=self.bg)
        self.lbl_fb.pack(fill="x", pady=(6, 2))
        self.lbl_expl = tk.Label(wrap, text="", font=(self.fam, 11), anchor="w", justify="left",
                                 fg=COL_TESTO, wraplength=900, bg=self.bg)
        self.lbl_expl.pack(fill="x")
        wrap.bind("<Configure>", lambda e: self.lbl_expl.config(wraplength=e.width - 20))

        brow2 = ttk.Frame(wrap)
        brow2.pack(fill="x", pady=14)
        self.btn_next = tk.Button(brow2, text="Prossima domanda ▶", command=self.q_next, font=self.f_bold,
                                  relief="flat", bg="#16324f", fg="white", activebackground="#0d2237",
                                  activeforeground="white", padx=18, pady=8, cursor="hand2")
        self.btn_try = tk.Button(brow2, text="Prova nel simulatore", command=self.q_try, font=self.f_bold,
                                 relief="flat", bg="#d9e2ec", activebackground="#bcccdc", padx=18, pady=8,
                                 cursor="hand2")
        self.btn_start = tk.Button(brow2, text="Inizia un nuovo quiz (4 scenari)", command=self.q_start,
                                   font=self.f_bold, relief="flat", bg="#d64541", fg="white",
                                   activebackground="#b8322e", activeforeground="white", padx=18, pady=8,
                                   cursor="hand2")
        self.q_show_idle()

    def q_show_idle(self) -> None:
        self.lbl_qhead.config(text="Verifica le tue conoscenze")
        self.lbl_qscore.config(text="Riceverai 4 scenari casuali: decidi se l'auto riesce a fermarsi in tempo.")
        self.lbl_qtext.config(text="Premi il pulsante per iniziare.")
        self.lbl_qask.config(text="")
        self.lbl_fb.config(text="")
        self.lbl_expl.config(text="")
        self.btn_si.config(state="disabled")
        self.btn_no.config(state="disabled")
        self.btn_next.pack_forget()
        self.btn_try.pack_forget()
        self.btn_start.pack(side="left")

    @staticmethod
    def genera_scenario(vuole_ok: bool) -> dict:
        for _ in range(2000):
            v = random.choice(range(30, 131, 10))
            cond = random.choice(list(ph.CONDIZIONI))
            strada = random.choice(list(ph.STRADE))
            veic = random.choice(list(ph.VEICOLI))
            r0 = ph.calcola(v, 100, ph.CONDIZIONI[cond][0], ph.STRADE[strada][0], ph.VEICOLI[veic][0])
            if vuole_ok:
                d = round(r0.s_arresto + random.uniform(6, 35))
            else:
                d = round(r0.s_arresto - random.uniform(6, max(7.0, 0.5 * r0.s_arresto)))
            if not (10 <= d <= 180):
                continue
            r = ph.calcola(v, d, ph.CONDIZIONI[cond][0], ph.STRADE[strada][0], ph.VEICOLI[veic][0])
            if vuole_ok and r.margine >= 4:
                return {"v": v, "d": d, "cond": cond, "strada": strada, "veic": veic, "r": r}
            if not vuole_ok and r.margine <= -4:
                return {"v": v, "d": d, "cond": cond, "strada": strada, "veic": veic, "r": r}
        v = 50
        r = ph.calcola(v, 20 if not vuole_ok else 90, 1.0, 0.8, 1.0)
        return {"v": v, "d": int(r.distanza), "cond": DEF_COND, "strada": DEF_STRADA, "veic": DEF_VEICOLO, "r": r}

    def q_start(self) -> None:
        mix = [True, True, False, False]
        random.shuffle(mix)
        self.q_list = [self.genera_scenario(m) for m in mix]
        self.q_idx = 0
        self.q_score = 0
        self.q_show_question()

    def q_show_question(self) -> None:
        s = self.q_list[self.q_idx]
        self.q_answered = False
        self.lbl_qhead.config(text=f"Domanda {self.q_idx + 1} di {len(self.q_list)}")
        self.lbl_qscore.config(text=f"Punteggio: {self.q_score}/{self.q_idx}")
        self.lbl_qtext.config(
            text=(f"Un'auto viaggia a {s['v']} km/h ({fmt(ph.kmh_to_ms(s['v']), 1)} m/s). "
                  f"A {s['d']} m davanti a lei compare un ostacolo fermo (una coda).\n\n"
                  f"•  Guidatore: {s['cond']}\n•  Strada: {s['strada']}\n•  Veicolo: {s['veic']}"))
        self.lbl_qask.config(text="L'auto riesce a fermarsi prima di colpire l'ostacolo?")
        self.lbl_fb.config(text="")
        self.lbl_expl.config(text="")
        self.btn_si.config(state="normal")
        self.btn_no.config(state="normal")
        self.btn_start.pack_forget()
        self.btn_next.pack_forget()
        self.btn_try.pack_forget()

    def q_answer(self, risposta_ok: bool) -> None:
        if self.q_answered:
            return
        self.q_answered = True
        s = self.q_list[self.q_idx]
        r: ph.Risultato = s["r"]
        corretto = (r.margine >= 0) == risposta_ok
        if corretto:
            self.q_score += 1
            self.lbl_fb.config(text="✔ Risposta corretta!", fg=COL_OK)
        else:
            self.lbl_fb.config(text="✘ Risposta sbagliata.", fg=COL_KO)

        pesa_rea = 100.0 * r.s_reazione / r.s_arresto
        base = (f"Spazio di reazione: {fmt(r.v_ms)} m/s × {fmt(r.t_reazione)} s = {fmt(r.s_reazione)} m.  "
                f"Spazio di frenata: v² / (2·μ·g) con decelerazione {fmt(r.decel)} m/s² = {fmt(r.s_frenata)} m.  "
                f"Spazio di arresto totale: {fmt(r.s_arresto)} m.\n\n")
        if r.margine >= 0:
            esito = (f"L'ostacolo è a {s['d']} m, quindi l'auto si ferma con {fmt(r.margine)} m di margine: "
                     f"hai ancora {fmt(max(0, r.t_disponibile), 2)} s di tempo a disposizione, "
                     f"contro i {fmt(r.t_reazione)} s che servono per reagire.")
        else:
            esito = (f"L'ostacolo è a soli {s['d']} m, meno dei {fmt(r.s_arresto)} m necessari per fermarsi: "
                     f"l'auto lo colpisce con una velocità residua di circa {fmt(r.v_impatto_kmh, 0)} km/h "
                     f"(il tempo disponibile per reagire sarebbe stato di {fmt(max(0, r.t_disponibile), 2)} s, "
                     f"ma ne servivano {fmt(r.t_reazione)}).")
        lezione = (f"\n\nIn questo caso la reazione pesa il {fmt(pesa_rea, 0)}% dello spazio di arresto "
                   f"e la frenata il {fmt(100 - pesa_rea, 0)}%. Ricorda: raddoppiando la velocità lo spazio di "
                   f"reazione raddoppia, quello di frenata quadruplica.")
        self.lbl_expl.config(text=base + esito + lezione)
        self.btn_si.config(state="disabled")
        self.btn_no.config(state="disabled")
        self.lbl_qscore.config(text=f"Punteggio: {self.q_score}/{self.q_idx + 1}")
        self.btn_try.pack(side="left")
        last = self.q_idx == len(self.q_list) - 1
        self.btn_next.config(text="Vedi il risultato ▶" if last else "Prossima domanda ▶")
        self.btn_next.pack(side="left", padx=10)

    def q_next(self) -> None:
        self.q_idx += 1
        if self.q_idx >= len(self.q_list):
            self.q_finish()
        else:
            self.q_show_question()

    def q_finish(self) -> None:
        n = len(self.q_list)
        if self.q_score == n:
            giudizio = "Ottimo! Hai chiara la relazione tra velocità, condizioni e spazio di arresto."
        elif self.q_score >= n - 1:
            giudizio = "Bene! Ripassa la scheda «Formule e teoria» per i dettagli."
        else:
            giudizio = "Puoi migliorare: prova con il simulatore a variare un parametro alla volta."
        self.lbl_qhead.config(text=f"Quiz concluso: {self.q_score} su {n}")
        self.lbl_qscore.config(text="")
        self.lbl_qtext.config(text=giudizio)
        self.lbl_qask.config(text="")
        self.lbl_fb.config(text="")
        self.lbl_expl.config(text="")
        self.btn_si.config(state="disabled")
        self.btn_no.config(state="disabled")
        self.btn_next.pack_forget()
        self.btn_try.pack_forget()
        self.btn_start.config(text="Nuovo quiz (4 nuovi scenari)")
        self.btn_start.pack(side="left")

    def q_try(self) -> None:
        s = self.q_list[self.q_idx]
        self.var_v.set(s["v"])
        self.var_d.set(s["d"])
        self.cb_cond.set(s["cond"])
        self.cb_strada.set(s["strada"])
        self.cb_veic.set(s["veic"])
        self.on_change()
        self.nb.select(self.tab_sim)

    # ------------------------------------------------------------------ Teoria
    def _build_teoria(self) -> None:
        t = self.tab_teo
        t.columnconfigure(0, weight=1)
        t.rowconfigure(0, weight=1)

        fr = ttk.Frame(t)
        fr.grid(row=0, column=0, sticky="nsew", padx=6, pady=6)
        fr.columnconfigure(0, weight=1)
        fr.rowconfigure(0, weight=1)
        txt = tk.Text(fr, wrap="word", font=(self.fam, 11), padx=16, pady=12, relief="flat",
                      bg="#fbfcfd", height=10)
        sb = ttk.Scrollbar(fr, orient="vertical", command=txt.yview)
        txt.configure(yscrollcommand=sb.set)
        txt.grid(row=0, column=0, sticky="nsew")
        sb.grid(row=0, column=1, sticky="ns")

        mono = ("Consolas" if sys.platform.startswith("win") else "DejaVu Sans Mono", 11, "bold")
        txt.tag_configure("h1", font=(self.fam, 15, "bold"), foreground="#16324f", spacing1=4, spacing3=6)
        txt.tag_configure("h2", font=(self.fam, 12, "bold"), foreground="#16324f", spacing1=12, spacing3=3)
        txt.tag_configure("f", font=mono, foreground="#8a1c1c", lmargin1=28, lmargin2=28, spacing1=2, spacing3=2)
        txt.tag_configure("t", font=(self.fam, 11), foreground=COL_TESTO)
        txt.tag_configure("tab", font=mono, foreground=COL_TESTO, lmargin1=28, lmargin2=28)

        def w(s: str, tag: str = "t") -> None:
            txt.insert("end", s + "\n", tag)

        w("Formule e teoria", "h1")
        w("Cosa succede quando compare un imprevisto?", "h2")
        w("Dal momento in cui il guidatore vede il pericolo a quando l'auto è ferma passano due fasi: "
          "nella prima l'auto continua alla stessa velocità (il guidatore sta ancora reagendo), nella seconda "
          "i freni rallentano il veicolo. La somma dei due spazi è lo spazio di arresto.")

        w("1) Le tre distanze", "h2")
        w("s_r = v · t_r                 spazio di reazione  (moto rettilineo uniforme)", "f")
        w("s_f = v² / (2 · μ · g)        spazio di frenata   (moto uniformemente decelerato)", "f")
        w("s_a = s_r + s_f               spazio di arresto", "f")
        w("dove v è la velocità in m/s, t_r il tempo di reazione in secondi, μ il coefficiente di aderenza "
          "tra pneumatici e strada, g = 9,81 m/s² l'accelerazione di gravità. La decelerazione massima è "
          "a = μ · g (moltiplicata per un fattore < 1 se pneumatici o freni sono in cattivo stato).")

        w("2) Conversione delle unità", "h2")
        w("v [m/s] = v [km/h] / 3,6          esempio: 90 km/h = 25 m/s", "f")

        w("3) Perché la velocità conta così tanto: dipendenza quadratica", "h2")
        w("Lo spazio di reazione cresce in modo lineare con la velocità, ma lo spazio di frenata cresce con il "
          "QUADRATO della velocità: raddoppiando la velocità la frenata diventa 4 volte più lunga, triplicandola "
          "diventa 9 volte più lunga. Energia cinetica: E = ½ · m · v², e i freni devono dissipare tutta quell'energia.")
        w("Esempio (asfalto asciutto, guidatore normale, auto in ottime condizioni):")
        w(f"{'km/h':>6}{'reazione':>12}{'frenata':>12}{'arresto':>12}", "tab")
        for kmh in (30, 50, 70, 90, 110, 130):
            r = ph.calcola(kmh, 100, 1.0, 0.8, 1.0)
            w(f"{kmh:>6}{fmt(r.s_reazione) + ' m':>12}{fmt(r.s_frenata) + ' m':>12}{fmt(r.s_arresto) + ' m':>12}", "tab")

        w("4) Tempo a disposizione per reagire", "h2")
        w("t_disp = (d − s_f) / v", "f")
        w("È il tempo massimo che si può «perdere» prima di premere il freno e riuscire comunque a fermarsi "
          "prima dell'ostacolo a distanza d. Se t_disp ≥ t_r ci si ferma in tempo; altrimenti c'è un impatto. "
          "Per questo distrazione, stanchezza e alcol sono così pericolosi: aumentano t_r e consumano lo spazio.")

        w("5) Velocità residua all'impatto", "h2")
        w("v_imp = √( v² − 2 · a · (d − s_r) )     se d > s_r;     v_imp = v     se d ≤ s_r", "f")
        w("Anche pochi metri di troppo possono significare un urto a decine di km/h: l'energia dell'urto cresce "
          "con il quadrato della velocità.")

        w("6) Distanza di sicurezza", "h2")
        w("d_sic ≈ 2 · v  (regola pratica dei «2 secondi»: la distanza percorsa in 2 s)", "f")
        w("Il Codice della Strada (art. 149) richiede di mantenere dal veicolo che precede una distanza tale da "
          "evitare collisioni, in relazione a velocità, condizioni del mezzo e della strada. La regola dei 2 "
          "secondi è un riferimento minimo con asfalto asciutto e guidatore attento: con pioggia va raddoppiata "
          "(circa 4 s), con neve o ghiaccio va aumentata ancora molto di più.")

        w("7) Parametri usati dal modello", "h2")
        w("Tempi di reazione:  normale 1,0 s · stanchezza 1,5 s · distrazione 2,0 s · alcol/sostanze 2,5 s e oltre", "tab")
        w("Aderenza μ:         asciutto 0,80 · bagnato 0,50 · neve 0,25 · ghiaccio 0,10", "tab")
        w("Fattore veicolo:    ottime 1,00 · pneumatici lisci 0,70 · ABS/freni affaticati 0,75", "tab")
        w("Esito:              Sicuro se il margine ≥ 5 m · Limite se 0 ≤ margine < 5 m · Impatto se margine < 0", "tab")

        w("8) Limiti del modello", "h2")
        w("Il modello è volutamente semplice: ostacolo fermo, strada piana e rettilinea, decelerazione costante, "
          "nessun vento. Nella realtà contano anche pendenza, peso del carico, tipo di asfalto, temperatura, "
          "stato di sospensioni e pneumatici e il comportamento individuale del guidatore. "
          "I valori sono indicativi a scopo didattico e non sostituiscono il Codice della Strada.")
        txt.configure(state="disabled")

        gf = ttk.LabelFrame(t, text=" Spazio di arresto in funzione della velocità (con i parametri attuali del simulatore) ")
        gf.grid(row=1, column=0, sticky="ew", padx=6, pady=(0, 6))
        gf.columnconfigure(0, weight=1)
        self.gcv = tk.Canvas(gf, bg="white", height=250, highlightthickness=0)
        self.gcv.grid(row=0, column=0, sticky="ew", padx=6, pady=6)
        self.gcv.bind("<Configure>", lambda e: self.draw_graph())

    def draw_graph(self) -> None:
        if not hasattr(self, "gcv") or self.res is None:
            return
        r = self.res
        c = self.gcv
        W = max(c.winfo_width(), 500)
        H = max(c.winfo_height(), 200)
        c.delete("all")
        left, right, top, bottom = 62, W - 24, 18, H - 42
        speeds = list(range(10, 151, 5))

        def parti(kmh: float):
            vm = kmh / 3.6
            sr = vm * r.t_reazione
            sf = vm * vm / (2 * r.decel)
            return sr, sf, sr + sf

        ymax_raw = parti(150)[2]
        step = 25 if ymax_raw < 250 else 50 if ymax_raw < 500 else 100
        ymax = math.ceil(ymax_raw / step) * step

        def px(kmh: float) -> float:
            return left + (kmh - 10) / 140 * (right - left)

        def py(m: float) -> float:
            return bottom - m / ymax * (bottom - top)

        y = 0
        while y <= ymax:
            c.create_line(left, py(y), right, py(y), fill="#e4e7eb")
            c.create_text(left - 6, py(y), text=f"{y}", anchor="e", font=(self.fam, 8), fill="#52606d")
            y += step
        for kmh in range(10, 151, 20):
            c.create_line(px(kmh), bottom, px(kmh), bottom + 4, fill="#52606d")
            c.create_text(px(kmh), bottom + 6, text=f"{kmh}", anchor="n", font=(self.fam, 8), fill="#52606d")
        c.create_line(left, top, left, bottom, fill="#52606d")
        c.create_line(left, bottom, right, bottom, fill="#52606d")
        c.create_text((left + right) / 2, H - 6, text="velocità (km/h)", anchor="s", font=(self.fam, 9), fill="#52606d")
        c.create_text(12, (top + bottom) / 2, text="metri", angle=90, font=(self.fam, 9), fill="#52606d")

        for idx, col in ((0, COL_REAZIONE), (1, COL_FRENATA), (2, "#16324f")):
            pts = []
            for kmh in speeds:
                pts += [px(kmh), py(parti(kmh)[idx])]
            c.create_line(pts, fill=col, width=3 if idx == 2 else 2, smooth=False)

        # marcatore velocità attuale
        sr, sf, sa = parti(r.v_kmh)
        c.create_line(px(r.v_kmh), top, px(r.v_kmh), bottom, fill="#9aa5b1", dash=(4, 3))
        for val, col in ((sr, COL_REAZIONE), (sf, COL_FRENATA), (sa, "#16324f")):
            c.create_oval(px(r.v_kmh) - 4, py(val) - 4, px(r.v_kmh) + 4, py(val) + 4, fill=col, outline="white")
        if px(r.v_kmh) - left > 150:
            c.create_text(px(r.v_kmh) - 10, py(sa) - 4, anchor="e", font=(self.fam, 9, "bold"),
                          fill="#16324f", text=f"{int(r.v_kmh)} km/h → {fmt(sa)} m")
        else:
            c.create_text(px(r.v_kmh) + 10, py(sa) + 16, anchor="w", font=(self.fam, 9, "bold"),
                          fill="#16324f", text=f"{int(r.v_kmh)} km/h → {fmt(sa)} m")

        lx = left + 12
        for col, nome in ((COL_REAZIONE, "reazione"), (COL_FRENATA, "frenata"), ("#16324f", "arresto totale")):
            c.create_line(lx, top + 6, lx + 22, top + 6, fill=col, width=3)
            c.create_text(lx + 28, top + 6, text=nome, anchor="w", font=(self.fam, 9))
            lx += 70 + len(nome) * 6


def main() -> None:
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
