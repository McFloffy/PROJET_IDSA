import numpy as np
from Solution_New  import solution
from kinetics_data_New import kinetics_data
import dataPetro_New as petro
from lectetat_New import lectetat
from mlocoke_New import mlocoke, plot_mlocoke_data

class Indices:
    i_INIT: int = 0
    i_RH:   int = 1
    i_O2:   int = 2
    i_Rsi:  int = 3
    i_Rsp:  int = 4
    i_RO2s: int = 5
    i_ROOH: int = 6
    i_ROOR: int = 7
    i_H2Ov: int = 8
    i_ROH:  int = 9
    i_ROs:  int = 10
    i_sOH:  int = 11
    i_R2:   int = 12
    def n_species(self) -> int:
        return 13  # fixe ici, simple et explicite

def run_quatrequ_config(
    dt: float,
    duree: float,
    krep: int,
    niter_override: int | None = None,
    nimod: int | None = None,
    TpetroOXY: float = 160.0,
    PpetroOXY: float = 1.031e6,
    Preexp_ref: float = 3.0e9,
    Ea_min: float = 8.0,
    init_file: str = "inipetro.txt",
    outdir: str = "MGLOBAL/CMEI_CURVES",
    progress_callback=None
) -> dict:
    NETAT = 3
    ind   = Indices()
    NESP  = ind.n_species()

################### État initial #########################################
    c  = np.zeros((NESP, NETAT), dtype=float)
    ci = np.zeros((NESP,), dtype=float)
    ci[ind.i_RH]   = 4.4
    ci[ind.i_O2]   = 1.8e-3
    ci[ind.i_INIT] = 1.0e-7

################### Rcupération des données de lectétats #########################################
    temps = 0.0
    try:
        temps, ci = lectetat(1, krep, NESP, temps, ci)
        
    except TypeError:
        temps, ci = lectetat(klec=1, krep=krep, nesp=NESP, temps=temps, ci=ci)

    c[:, :] = ci.reshape(-1, 1)

################## Cinétique ##################################################
    Ttest = TpetroOXY + 273.15
    
    petro.dataPetro(Ttest, PpetroOXY)  # Récupération des données Petro
    
    sousexp = -1000.0 * 4.18 / 8.314 / Ttest # Cacul du terme sous exponentielle
    
    liu     = kinetics_data(Ttest, Preexp_ref, sousexp, Ea_min)

################## Nombres d’itérations du solveur ############################
    if niter_override is not None and niter_override >= 0:
        niter = int(niter_override)
    else:
        niter = max(1, int(duree / dt))
        
################### Fréquence de sauvegarde des résultats #####################
    if nimod is None or nimod <= 0:
        nimod = max(1, niter // 100)  # ~100 points
    k_cur = 1

################### Boucle de clcul de la solution ############################
    tps, cs = [], []
    for it in range(1, niter + 1):
        temps += dt
        solution(k_cur, NESP, NETAT, c, dt, temps, ind, liu)
        if progress_callback and (it % 50 == 0 or it == niter - 1):
            progress_callback(it, niter)
        if it % nimod == 0:
            tps.append(temps)
            cs.append(c[:, k_cur].copy())

#################### Au moins un échantillon ##################################
    if not cs:
        tps.append(temps)
        cs.append(c[:, k_cur].copy())

#################### Sorties ##################################################
    tps_arr = np.asarray(tps, dtype=float)
    cs_arr  = np.vstack(cs).astype(float)
    out = mlocoke(NESP, niter, len(tps_arr), tps_arr, cs_arr, ind, petro.oxy)
    plot_mlocoke_data(tps, cs_arr, ind, petro.oxy ,use_single_color=True)
    

#################### Écriture état final ######################################
    ci_final = cs_arr[-1]
    lectetat(0, krep, NESP, temps, ci_final)

    # 🔽 NOUVEAU : on renvoie aussi les données pour l'IHM
    return {
        "out_files": out,   # si tu veux garder les chemins CSV
        "tps": tps_arr,
        "cs": cs_arr,
        "ind": ind,
        "oxy": petro.oxy,
    }


# -------------- Mode interactif (console) --------------
def program_quatrequ() -> None:
    print("Lecture fichier de reprise krep ? (0/1)")
    krep = int(input().strip())

    print("Pas de temps (s) ?")
    dt = float(input().strip())

    print("Durée (s) ?")
    duree = float(input().strip())

    print("Nombre d'iterations ? (laisser vide pour utiliser duree/dt)")
    raw = input().strip()
    niter_override = int(raw) if raw else None

    out = run_quatrequ_config(dt=dt, duree=duree, krep=krep, niter_override=niter_override)
    print("FIN DEPOSIT — résultats écrits :", out)

if __name__ == "__main__":
    program_quatrequ()