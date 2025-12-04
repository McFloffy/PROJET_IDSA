from dataclasses import dataclass
from math import exp

@dataclass(frozen=True)
class LiuParams:
    KHE1: float
    KHE2: float
    KHE3: float
    KHE4: float
    KON1: float
    KON2: float
    KON3: float
    KTD1: float
    KTD2: float

def kinetics_data(Ttest: float, Preexp: float, se: float, Ea: float,
                  *, verbose: bool = True, pause: bool = False) -> LiuParams:
    """
    Portage Python de la subroutine Fortran kinetics_data(Ttest, Preexp, se, Ea).

    - Ttest, Preexp, se, Ea : mêmes rôles que dans le Fortran (Ea non utilisé ici).
    - verbose=True  : imprime les (switch, valeur) comme le Fortran.
    - pause=False   : si True, attend un ENTER à la fin (équiv. read(5,*)).
    """
    zero = 0.0  # pour rester fidèle à 'exp(se*zero)'

    # ====================== Calcul des constantes ======================
    # Mécanisme de référence (Heneghan -> ONERA)
    KHE1 = 1.00e-03 * exp(se * zero)     # I           --KHE1--> Rsi
    KHE2 = Preexp   * exp(se * zero)     # R·(si/sp) + O2 --KHE2--> RO2s
    KHE3 = Preexp   * exp(se * 12.0)     # RO2s + RH   --KHE3--> ROOH + Rsp
    KHE4 = 3.90e+10 * exp(se * zero)     # RO2s + RO2s --KHE4--> ROOR + O2

    KON1 = 1.00e+15 * exp(se * 39.0)     # ROOH        --KON1--> ROs + sOH
    KON2 = Preexp   * exp(se * 10.0)     # ROs + RH    --KON2--> ROH + Rsp
    KON3 = Preexp   * exp(se * 10.0)     # sOH + RH    --KON3--> H2Ov + Rsp

    KTD1 = Preexp   * exp(se * zero)     # Rsp + Rsp   --KTD1--> R2
    KTD2 = Preexp   * exp(se * zero)     # Rsp + RO2s  --KTD2--> ROOR

    # ====================== Switchs de réduction =======================
    ngoHE1 = 1
    ngoHE2 = 1
    ngoHE3 = 1
    ngoHE4 = 1
    ngoON1 = 0
    ngoON2 = 0
    ngoON3 = 0
    ngoTD1 = 0
    ngoTD2 = 0

    # ====================== Application des switchs ====================
    KHE1 *= ngoHE1;  KHE2 *= ngoHE2;  KHE3 *= ngoHE3;  KHE4 *= ngoHE4
    KON1 *= ngoON1;  KON2 *= ngoON2;  KON3 *= ngoON3
    KTD1 *= ngoTD1;  KTD2 *= ngoTD2

    if verbose:
        print(ngoHE1, KHE1)
        print(ngoHE2, KHE2)
        print(ngoHE3, KHE3)
        print(ngoHE4, KHE4)
        print(ngoON1, KON1)
        print(ngoON2, KON2)
        print(ngoON3, KON3)
        print(ngoTD1, KTD1)
        print(ngoTD2, KTD2)

    if pause:
        input()  # équiv. read(5,*)

    return LiuParams(
        KHE1=KHE1, KHE2=KHE2, KHE3=KHE3, KHE4=KHE4,
        KON1=KON1, KON2=KON2, KON3=KON3,
        KTD1=KTD1, KTD2=KTD2,
    )