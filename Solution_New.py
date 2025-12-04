import numpy as np

def solution(k: int, nesp: int, netat: int, c: np.ndarray, dt: float, temps: float, ind, liu) -> None:

    ONE = 1.0

    # --- INDICAGE LOCAL ---
    iINIT = ind.i_INIT; iRH   = ind.i_RH;   iO2   = ind.i_O2
    iRsi  = ind.i_Rsi;  iRsp  = ind.i_Rsp;  iRO2s = ind.i_RO2s
    iROOH = ind.i_ROOH; iROOR = ind.i_ROOR; iH2Ov = ind.i_H2Ov
    iROH  = ind.i_ROH;  iROs  = ind.i_ROs;  isOH  = ind.i_sOH
    iR2   = ind.i_R2

    # 01) I --KHE1--> Rsi  (INITIATION)
    c[iINIT, k] = c[iINIT, k-1] * np.exp(-liu.KHE1 * dt)

    # 02) RH : HE3, ON2, ON3
    xnum   = c[iRH, k]
    xdenum = ONE + liu.KHE3 * c[iRO2s, k] * dt \
                  + liu.KON2 * c[iROs,  k] * dt \
                  + liu.KON3 * c[isOH,  k] * dt
    c[iRH, k] = xnum / xdenum

    # 03) O2 : HE2 (Rsi,Rsp) et HE4
    xnum   = c[iO2, k] + liu.KHE4 * c[iRO2s, k] * c[iRO2s, k] * dt
    xdenum = ONE + liu.KHE2 * c[iRsi, k] * dt + liu.KHE2 * c[iRsp, k] * dt
    c[iO2, k] = xnum / xdenum

    # 04) Rsi : HE1, HE2
    xnum   = c[iRsi, k] + liu.KHE1 * c[iINIT, k] * dt
    xdenum = ONE + liu.KHE2 * c[iO2, k] * dt
    c[iRsi, k] = xnum / xdenum

    # 05) Rsp : HE2, HE3, ON2, ON3, TD1, TD2
    xnum = (c[iRsp, k]
            + liu.KHE3 * c[iRO2s, k] * c[iRH,  k] * dt
            + liu.KON2 * c[iROs,  k] * c[iRH,  k] * dt
            + liu.KON3 * c[isOH,  k] * c[iRH,  k] * dt)
    xdenum = (ONE
              + liu.KHE2 * c[iO2,   k] * dt
              + liu.KTD1 * c[iRsp,  k] * dt
              + liu.KTD2 * c[iRO2s, k] * dt)
    c[iRsp, k] = xnum / xdenum

    # 06) RO2s : HE2 (Rsi,Rsp), HE3, HE4, TD2
    xnum = (c[iRO2s, k]
            + liu.KHE2 * c[iO2, k] * c[iRsi, k] * dt
            + liu.KHE2 * c[iO2, k] * c[iRsp, k] * dt)
    xdenum = (ONE
              + liu.KHE3 * c[iRH,   k] * dt
              + liu.KHE4 * c[iRO2s, k] * dt
              + liu.KTD2 * c[iRsp,  k] * dt)
    c[iRO2s, k] = xnum / xdenum

    # 07) ROOH : HE3, ON1
    xnum   = c[iROOH, k] + liu.KHE3 * c[iRO2s, k] * c[iRH, k] * dt
    xdenum = ONE + liu.KON1 * dt
    c[iROOH, k] = xnum / xdenum

    # 08) ROOR : HE4, TD2
    xnum = (c[iROOR, k]
            + liu.KHE4 * c[iRO2s, k] * c[iRO2s, k] * dt
            + liu.KTD2 * c[iRsp,  k] * c[iRO2s, k] * dt)
    c[iROOR, k] = xnum  # xdenum = 1

    # 09) H2Ov : ON3
    xnum = c[iH2Ov, k] + liu.KON3 * c[isOH, k] * c[iRH, k] * dt
    c[iH2Ov, k] = xnum  # xdenum = 1

    # 10) ROH : ON2
    xnum = c[iROH, k] + liu.KON2 * c[iROs, k] * c[iRH, k] * dt
    c[iROH, k] = xnum  # xdenum = 1

    # 11) ROs : ON1, ON2
    xnum   = c[iROs, k] + liu.KON1 * c[iROOH, k] * dt
    xdenum = ONE + liu.KON2 * c[iRH, k] * dt
    c[iROs, k] = xnum / xdenum

    # 12) sOH : ON1, ON3
    xnum   = c[isOH, k] + liu.KON1 * c[iROOH, k] * dt
    xdenum = ONE + liu.KON3 * c[iRH,  k] * dt
    c[isOH, k] = xnum / xdenum

    # 13) R2 : TD1
    xnum = c[iR2, k] + liu.KTD1 * c[iRsp, k] * c[iRsp, k] * dt
    c[iR2, k] = xnum  # xdenum = 1