import numpy as np
import matplotlib.pyplot as plt

def plot_mlocoke_data(tps, csauv, ind, oxy=None):
    """
    tps   : (compteur,)
    csauv : (compteur, nesp)
    ind   : objet avec indices des espèces (i_RH, i_O2, etc.)
    oxy   : objet avec Ppascal, Tkelvin, Vg_mcube, Vf_litre   (facultatif)
    """

    # -----------------------------------------------------------
    # 1) Plot RH, O2, ROOH, ROOR
    # -----------------------------------------------------------
    plt.figure(figsize=(10, 5))
    plt.plot(tps, csauv[:, ind.i_RH],   label="RH")
    plt.plot(tps, csauv[:, ind.i_O2],   label="O2")
    plt.plot(tps, csauv[:, ind.i_ROOH], label="ROOH")
    plt.plot(tps, csauv[:, ind.i_ROOR], label="ROOR")

    plt.xlabel("Temps")
    plt.ylabel("Concentration")
    plt.title("RH / O2 / ROOH / ROOR")
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.show()

    # -----------------------------------------------------------
    # 2) Plot INIT, Rsi, Rsp, RO2s, O2
    # -----------------------------------------------------------
    plt.figure(figsize=(10, 5))
    plt.plot(tps, csauv[:, ind.i_INIT], label="INIT")
    plt.plot(tps, csauv[:, ind.i_Rsi],  label="Rsi")
    plt.plot(tps, csauv[:, ind.i_Rsp],  label="Rsp")
    plt.plot(tps, csauv[:, ind.i_RO2s], label="RO2s")
    plt.plot(tps, csauv[:, ind.i_O2],   label="O2")

    plt.xlabel("Temps")
    plt.ylabel("Concentration")
    plt.title("INIT / Rsi / Rsp / RO2s / O2")
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.show()

    # -----------------------------------------------------------
    # 3) Plot Pression modèle vs expérimental (si oxy fourni)
    # -----------------------------------------------------------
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
        plt.plot(tps, Pe_mod, label="Pression modèle")
        plt.xlabel("Temps")
        plt.ylabel("Pression (Pa)")
        plt.title("Pression modèle (sans CSV)")
        plt.grid(True)
        plt.legend()
        plt.tight_layout()
        plt.show()

