from dataclasses import dataclass
from typing import Optional

@dataclass(frozen=True, slots=True)
class OxyProps:
    Ppascal:   float
    Tkelvin:   float
    Vt_litre:  float
    Vf_litre:  float
    Vg_litre:  float
    Vg_mcube:  float
    nmolO2t0:  float
    MmolRHsi:  float
    MmolO2si:  float
    MvolRHsi:  float
    SatO2_ppm: float
    dilumass:  float
    MvolMELsi: float
    MassLiqsi: float
    MassRHsi:  float
    MassO2si:  float
    MolRHliq:  float
    MolO2liq:  float
    cmolRHgsl: float
    cmolO2gsl: float

oxy: Optional[OxyProps] = None

def dataPetro(Ttest: float, PpetroOXY: float, *, verbose: bool = True) -> OxyProps:

    un  = 1.0
    rgp = 8.3145  # J/(mol·K)

    # Entrées
    Ppascal = PpetroOXY        # Pa
    Tkelvin = Ttest            # K

    # Volumes
    Vt_litre = 27.3100e-03     # L
    Vf_litre = 5.2281e-03      # L
    Vg_litre = Vt_litre - Vf_litre
    Vg_mcube = 1.0e-03 * Vg_litre  # m^3 (1 L = 1e-3 m^3)

    # Gaz O2 en tête au départ
    nmolO2t0 = Ppascal * Vg_mcube / rgp / Tkelvin  # mol

    # Propriétés mélange / solutés
    MmolRHsi  = 170.33584e-03  # kg/mol (C12H26)
    MmolO2si  = 31.99900e-03   # kg/mol (O2)
    MvolRHsi  = 766.0          # kg/m^3 (≈ g/L)
    SatO2_ppm = 60.0           # mg O2 / kg RH
    dilumass  = 1.0e-06 * SatO2_ppm  # gO2/gRH (→ 60e-6)

    # Masse volumique du mélange RH + O2 dissous
    MvolMELsi = MvolRHsi * (un + dilumass)  # kg/m^3

    # Masses dans le volume liquide Vf
    MassLiqsi = MvolMELsi * 1.0e-03 * Vf_litre   # kg
    MassRHsi  = MassLiqsi / (un + dilumass)      # kg
    MassO2si  = dilumass * MassRHsi              # kg

    # Moles dissoutes et concentrations molaires (mol/L)
    MolRHliq  = MassRHsi / MmolRHsi
    MolO2liq  = MassO2si / MmolO2si
    cmolRHgsl = MolRHliq / Vf_litre
    cmolO2gsl = MolO2liq / Vf_litre

    props = OxyProps(
        Ppascal=Ppascal, Tkelvin=Tkelvin,
        Vt_litre=Vt_litre, Vf_litre=Vf_litre, Vg_litre=Vg_litre, Vg_mcube=Vg_mcube,
        nmolO2t0=nmolO2t0,
        MmolRHsi=MmolRHsi, MmolO2si=MmolO2si, MvolRHsi=MvolRHsi,
        SatO2_ppm=SatO2_ppm, dilumass=dilumass, MvolMELsi=MvolMELsi,
        MassLiqsi=MassLiqsi, MassRHsi=MassRHsi, MassO2si=MassO2si,
        MolRHliq=MolRHliq, MolO2liq=MolO2liq,
        cmolRHgsl=cmolRHgsl, cmolO2gsl=cmolO2gsl
    )

    # side-effect façon Fortran : mettre à jour le "module" global
    global oxy
    oxy = props

    if verbose:
        print("oxy%cmolRHgsl = ", props.cmolRHgsl)
        print("oxy%cmolO2gsl = ", props.cmolO2gsl)

    return props