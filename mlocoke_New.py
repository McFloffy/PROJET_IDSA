import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path
from typing import Sequence

def mlocoke(
    nesp: int,
    nit: int,                     # conservé pour signature (non utilisé, comme en Python)
    compteur: int,                # nb d’échantillons sauvés
    tps: Sequence[float],         # len == compteur
    csauv: np.ndarray,            # shape == (compteur, nesp)
    ind,                          # objet avec attributs i_INIT, i_RH, i_O2, i_Rsi, i_Rsp, i_RO2s, i_ROOH, i_ROOR
    oxy,                          # objet avec nmolO2t0, Ppascal, Tkelvin, Vg_mcube, Vf_litre
    outdir: str = "MGLOBAL/CMEI_CURVES",
    results_expe_path: str = "Results_expe.txt",
) -> dict:

    # ---- constantes / formats (fidèles au Fortran) ----
    epsi  = 1.0e-20
    out = {}
    outdir_path = Path(outdir)
    outdir_path.mkdir(parents=True, exist_ok=True)

    # Normalisation des entrées
    tps = np.asarray(tps, dtype=float)
    csauv = np.asarray(csauv, dtype=float)
    if csauv.shape != (compteur, nesp):
        raise ValueError(f"csauv doit avoir shape ({compteur}, {nesp}), reçu {csauv.shape}")
    if tps.shape[0] != compteur:
        raise ValueError(f"tps doit avoir longueur {compteur}, reçu {tps.shape[0]}")

    # ==========================
    # FICHIER 1 : RH, O2, ROOH, ROOR
    # ==========================
    fname1 = outdir_path / "JUNE_RH-02-ROOH_vs_Time.csv"
    with fname1.open("w", encoding="utf-8") as f:
        f.write('"Temps" , "RH", "O2", "ROOH", "ROOR"\n')
        for it in range(compteur):
            O2  = 0.0 if csauv[it, ind.i_O2]  <= epsi else csauv[it, ind.i_O2]
            RH  = csauv[it, ind.i_RH]
            ROOH= csauv[it, ind.i_ROOH]
            ROOR= csauv[it, ind.i_ROOR]
            # format Fortran approx:  E14.7 pour temps, E17.10 pour colonnes
            f.write(f" {tps[it]:14.7E} , {RH:17.10E} , {O2:17.10E} , {ROOH:17.10E} , {ROOR:17.10E}\n")
    out["csv_1"] = str(fname1)

    # ==========================
    # FICHIER 2 : INIT, Rsi, Rsp, RO2s, O2
    # ==========================
    fname2 = outdir_path / "JUNE_INIT-Rsi-Rsp_RO2s_O2vs_Time.csv"
    with fname2.open("w", encoding="utf-8") as f:
        f.write('"Temps" , "INIT", "Rsi", "Rsp", "RO2s", "O2"\n')
        for it in range(compteur):
            INIT = csauv[it, ind.i_INIT]
            Rsi  = csauv[it, ind.i_Rsi]
            Rsp  = csauv[it, ind.i_Rsp]
            RO2s = 0.0 if csauv[it, ind.i_RO2s] <= epsi else csauv[it, ind.i_RO2s]
            O2   = 0.0 if csauv[it, ind.i_O2]   <= epsi else csauv[it, ind.i_O2]
            f.write(f" {tps[it]:14.7E} , {INIT:17.10E} , {Rsi:17.10E} , {Rsp:17.10E} , {RO2s:17.10E} , {O2:17.10E}\n")
    out["csv_2"] = str(fname2)

    # ==========================
    # FICHIER 3 : PRESSION (lecture Results_expe.txt)
    # ==========================
    # Lecture fichier expérimental (1 ligne d’en-tête + 73 lignes tsec, Pexpe)
    tsec = []
    Pexpe = []
    rep_in = Path(results_expe_path)
    if rep_in.exists():
        with rep_in.open("r", encoding="utf-8") as fr:
            for ln in fr:
                ln = ln.strip()
                if not ln:
                    continue
                parts = ln.replace(",", " ").split()
                if len(parts) >= 2:
                    try:
                        tsec.append(float(parts[0]))
                        Pexpe.append(float(parts[1]))
                    except ValueError:
                        pass
    tsec  = np.asarray(tsec, dtype=float)
    Pexpe = np.asarray(Pexpe, dtype=float)

    # Construire Pe(it) ~ logique Fortran
    Pe = np.full(compteur, -1.0e6, dtype=float)
    if tsec.size > 0:
        i = 0
        for it in range(compteur):
            while i < tsec.size and tps[it] > tsec[i]:
                Pe[it] = Pexpe[i]
                i += 1
            # sinon Pe[it] reste à -1e6 si tps[it] <= tsec[i]

    fname3 = outdir_path / "PREINSTA_vs_Time.csv"
    with fname3.open("w", encoding="utf-8") as f:
        f.write('"Temps" , "PRESSION", "CONC_O2", "Pe"\n')
        # Ligne initiale : 0, Ppascal, nmolO2t0, Ppascal
        f.write(f" {0.0:9.3f} , {oxy.Ppascal:18.9E} , {oxy.nmolO2t0:18.9E} , {oxy.Ppascal:18.9E}\n")

        ezz0 = oxy.nmolO2t0
        Rgas = 8.314
        for it in range(1, compteur):
            # Δmoles O2 dissous sur l'intervalle -> variation moles gaz ezz
            delta_O2_mol = (csauv[it, ind.i_O2] - csauv[it-1, ind.i_O2]) * 1.0e-3 * oxy.Vf_litre
            ezz = ezz0 + delta_O2_mol
            Pezz = ezz * Rgas * oxy.Tkelvin / oxy.Vg_mcube
            conc_O2 = max(1.0e-10, csauv[it, ind.i_O2])
            # format approx Fortran: F9.3, E18.9, E18.9, E18.9
            f.write(f" {tps[it]:9.3f} , {Pezz:18.9E} , {conc_O2:18.9E} , {Pe[it]:18.9E}\n")
            ezz0 = ezz
    out["csv_3"] = str(fname3)

    return out

def plot_mlocoke_data(tps, csauv, ind, oxy=None, use_single_color=False):
    """
    tps   : (compteur,)
    csauv : (compteur, nesp)
    ind   : objet avec indices des espèces (i_RH, i_O2, etc.)
    oxy   : objet avec Ppascal, Tkelvin, Vg_mcube, Vf_litre (optionnel)
    use_single_color : True = tout en orange ; False = couleurs auto
    """

    # ---- MODE SOMBRE ----
    plt.style.use("dark_background")

    # ---- ORANGE unique si demandé ----
    color = None
    if use_single_color:
        color = "orange"

    # ---- Liste automatique des espèces ----
    species = {
        name[2:].upper(): getattr(ind, name)
        for name in dir(ind)
        if name.startswith("i_")
    }

    # ---- Plot par espèce ----
    for sp_name, sp_index in species.items():
        plt.figure(figsize=(10, 5))

        if use_single_color:
            plt.plot(tps, csauv[:, sp_index], label=sp_name, color=color)
        else:
            plt.plot(tps, csauv[:, sp_index], label=sp_name)  # couleur auto

        plt.xlabel("Temps", color="white")
        plt.ylabel("Concentration", color="white")
        plt.title(f"Évolution de l'espèce : {sp_name}", color="white")
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        plt.show()

    # ---- Pression modèle si oxy existe ----
    if oxy is not None:
        Rgas = 8.314
        ezz0 = oxy.nmolO2t0
        Pe_mod = np.zeros_like(tps)

        for it in range(1, len(tps)):
            delta = (csauv[it, ind.i_O2] - csauv[it-1, ind.i_O2]) * 1e-3 * oxy.Vf_litre
            ezz = ezz0 + delta
            Pe_mod[it] = ezz * Rgas * oxy.Tkelvin / oxy.Vg_mcube
            ezz0 = ezz

        plt.figure(figsize=(10, 5))

        if use_single_color:
            plt.plot(tps, Pe_mod, label="Pression modèle", color=color)
        else:
            plt.plot(tps, Pe_mod, label="Pression modèle")

        plt.xlabel("Temps", color="white")
        plt.ylabel("Pression (Pa)", color="white")
        plt.title("Pression modèle (sans CSV)", color="white")
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        plt.show()

