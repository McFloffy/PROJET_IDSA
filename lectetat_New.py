import numpy as np
from pathlib import Path

def lectetat(
    klec: int,
    krep: int,
    nesp: int,
    temps: float,
    ci: np.ndarray,
    *,
    init_file: str = "inipetro.txt",
    rep_file: str  = "repfile.txt",
) -> tuple[float, np.ndarray]:

    ci = np.asarray(ci, dtype=float)
    if ci.shape != (nesp,):
        raise ValueError(f"ci doit avoir la forme ({nesp},), reçu {ci.shape}")

    ZERO = 0.0

    if klec == 1:
        # --------- LECTURE ---------
        fname = init_file if krep == 0 else rep_file
        p = Path(fname)
        if not p.exists():
            # Comportement pragmatique: si pas de fichier, on laisse temps/ci inchangés
            return temps, ci

        with p.open("r", encoding="utf-8") as f:
            lines = [ln.strip() for ln in f if ln.strip()]

        # 1ère ligne: temps, puis 13 lignes pour les espèces dans l'ordre:
        # INIT, RH, O2, Rsi, Rsp, RO2s, ROOH, ROOR, H2Ov, ROH, ROs, sOH, R2
        try:
            t_read = float(lines[0])
        except (IndexError, ValueError):
            t_read = temps  # fallback minimaliste

        vals = []
        for i in range(1, min(1 + nesp, len(lines))):
            try:
                vals.append(float(lines[i]))
            except ValueError:
                vals.append(0.0)

        # complète si besoin
        if len(vals) < nesp:
            vals += [0.0] * (nesp - len(vals))

        ci_new = np.array(vals[:nesp], dtype=float)
        return t_read, ci_new

    else:
        # --------- ÉCRITURE ---------
        # Nettoyage très faible comme Fortran: seuil 1e-13 -> 0
        ci_out = ci.copy()
        ci_out[ci_out <= 1e-13] = ZERO

        with Path(rep_file).open("w", encoding="utf-8") as f:
            f.write(f"{temps:.17E}\n")
            for k in range(min(7, nesp)):
                f.write(f" {ci_out[k]:23.17E}\n")

        return temps, ci_out