# -*- coding: utf-8 -*-
"""
physics.py - Modello fisico semplificato (solo libreria standard).

Valori indicativi a scopo didattico; non sostituiscono il Codice della Strada.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

G = 9.81  # accelerazione di gravita' [m/s^2]

# Margine (m) sotto il quale l'esito e' considerato "al limite"
MARGINE_LIMITE = 5.0

# Lunghezza indicativa di un'auto [m] (solo per la grafica)
LUNGHEZZA_AUTO = 4.5

# etichetta -> (tempo di reazione [s], descrizione breve)
CONDIZIONI = {
    "Normale (~1,0 s)": (1.0, "Guidatore sveglio e attento"),
    "Stanchezza (~1,5 s)": (1.5, "Colpi di sonno, fatica, riflessi rallentati"),
    "Distrazione / Smartphone (~2,0 s)": (2.0, "Sguardo e attenzione lontani dalla strada"),
    "Alcol / sostanze (~2,5 s e oltre)": (2.5, "Riflessi molto ridotti, percezione alterata"),
}

# etichetta -> (coefficiente di aderenza mu, descrizione breve)
STRADE = {
    "Asciutto": (0.80, "Asfalto asciutto, buona aderenza"),
    "Bagnato / Pioggia": (0.50, "Asfalto bagnato"),
    "Neve": (0.25, "Neve compatta"),
    "Ghiaccio": (0.10, "Lastra di ghiaccio"),
}

# etichetta -> (fattore sulla decelerazione disponibile, descrizione breve)
VEICOLI = {
    "Ottime condizioni": (1.00, "Freni e pneumatici efficienti"),
    "Pneumatici lisci": (0.70, "Battistrada consumato: meno grip"),
    "ABS malfunzionante / freni affaticati": (0.75, "Frenata meno efficace e meno stabile"),
}


def kmh_to_ms(v_kmh: float) -> float:
    return v_kmh / 3.6


def ms_to_kmh(v_ms: float) -> float:
    return v_ms * 3.6


@dataclass
class Risultato:
    v_kmh: float
    v_ms: float
    distanza: float          # distanza iniziale dall'ostacolo [m]
    t_reazione: float        # [s]
    mu: float
    fattore_veicolo: float
    decel: float             # decelerazione effettiva [m/s^2]
    s_reazione: float        # spazio di reazione [m]
    s_frenata: float         # spazio di frenata [m]
    s_arresto: float         # spazio di arresto totale [m]
    t_frenata: float         # durata della frenata fino all'arresto [s]
    t_disponibile: float     # tempo massimo a disposizione per reagire [s] (puo' essere <0)
    margine: float           # distanza - spazio di arresto [m] (<0: impatto)
    esito: str               # "Sicuro" | "Limite" | "Impatto"
    v_impatto_kmh: float     # velocita' residua all'impatto [km/h] (0 se non c'e' impatto)
    dist_2s: float           # distanza di sicurezza "regola dei 2 secondi" [m]


def calcola(v_kmh: float, distanza: float, t_reazione: float,
            mu: float, fattore_veicolo: float = 1.0) -> Risultato:
    """Calcola spazi, tempi ed esito per i parametri dati."""
    v = kmh_to_ms(v_kmh)
    a = max(mu * fattore_veicolo * G, 1e-6)

    s_r = v * t_reazione
    s_f = v * v / (2.0 * a)
    s_a = s_r + s_f
    t_f = v / a

    # Tempo massimo che si puo' "sprecare" prima di iniziare a frenare,
    # percorrendo ancora a velocita' costante, per fermarsi esattamente all'ostacolo
    t_disp = (distanza - s_f) / v if v > 0 else float("inf")

    margine = distanza - s_a
    if margine >= MARGINE_LIMITE:
        esito = "Sicuro"
    elif margine >= 0:
        esito = "Limite"
    else:
        esito = "Impatto"

    v_imp = 0.0
    if margine < 0:
        if distanza <= s_r:
            v_imp = v  # l'ostacolo e' raggiunto prima ancora di frenare
        else:
            residuo = distanza - s_r  # spazio disponibile per frenare
            v_imp = math.sqrt(max(0.0, v * v - 2.0 * a * residuo))

    return Risultato(
        v_kmh=v_kmh, v_ms=v, distanza=distanza, t_reazione=t_reazione,
        mu=mu, fattore_veicolo=fattore_veicolo, decel=a,
        s_reazione=s_r, s_frenata=s_f, s_arresto=s_a, t_frenata=t_f,
        t_disponibile=t_disp, margine=margine, esito=esito,
        v_impatto_kmh=ms_to_kmh(v_imp), dist_2s=2.0 * v,
    )


def posizione_e_velocita(r: Risultato, t: float):
    """
    Posizione x [m] (paraurti anteriore, origine = punto dell'imprevisto) e velocita' [m/s]
    all'istante t [s]. Fase: 'reazione', 'frenata' oppure 'fermo'.
    Non considera l'ostacolo (la clip all'impatto si fa nella grafica).
    """
    if t <= r.t_reazione:
        return r.v_ms * t, r.v_ms, "reazione"
    tb = t - r.t_reazione
    if tb >= r.t_frenata:
        return r.s_arresto, 0.0, "fermo"
    x = r.s_reazione + r.v_ms * tb - 0.5 * r.decel * tb * tb
    v = r.v_ms - r.decel * tb
    return x, v, "frenata"


def durata_totale(r: Risultato) -> float:
    return r.t_reazione + r.t_frenata
