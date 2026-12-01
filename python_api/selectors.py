"""Named model selectors; all defaults come from the canonical model registry."""
from .simple import select

def Shaw1972():
    """Shaw (1972) — Eq. 3. No editable parameters."""
    return select("Shaw1972")

def HuiZhang2007():
    """Hui & Zhang (2007) — Eq. 4. No editable parameters."""
    return select("HuiZhang2007")

def Giordano2008():
    """Giordano et al. (2008) — Eq. 1. No editable parameters."""
    return select("Giordano2008")

def Vetere2008():
    """Vetere et al. (2008) — Eq. 4. No editable parameters."""
    return select("Vetere2008")

def DiGenova2023():
    """Di Genova et al. (2023) — Eq. 1. No editable parameters."""
    return select("DiGenova2023")

def Valdivia2023():
    """Valdivia et al. (2023) — Eq. 5. No editable parameters."""
    return select("Valdivia2023")

def Fanesi2025():
    """Fanesi et al. (2025) — Eq. 8. No editable parameters."""
    return select("Fanesi2025")

def Valdivia2025():
    """Valdivia et al. (2025) — Eq. 5. No editable parameters."""
    return select("Valdivia2025")

def Dominijanni2026():
    """Dominijanni et al. (2026) — Eq. 6. No editable parameters."""
    return select("Dominijanni2026")

def Stopponi2026():
    """Stopponi et al. (2026) — Eq. 4. No editable parameters."""
    return select("Stopponi2026")

def Roscoe1952():
    """Roscoe (1952) — Eq. 3. No editable parameters."""
    return select("Roscoe1952")

def Krieger1959(*, phi_m: float | None = None, intrinsic_viscosity: float | None = None):
    """Krieger & Dougherty (1959) — Eq. 27. Omitted parameters use model defaults."""
    return select("Krieger1959", phi_m=phi_m, intrinsic_viscosity=intrinsic_viscosity)

def Caricchi2007(*, strain_rate: float | None = None):
    """Caricchi et al. (2007) — Eq. 3. Omitted parameters use model defaults."""
    return select("Caricchi2007", strain_rate=strain_rate)

def Costa2009(*, phi_star: float | None = None, gamma_exponent: float | None = None, xi: float | None = None):
    """Costa et al. (2009) — Eqs. 1–2. Omitted parameters use model defaults."""
    return select("Costa2009", phi_star=phi_star, gamma_exponent=gamma_exponent, xi=xi)

def Vona2011(*, rp: float | None = None, alpha: float | None = None, gamma: float | None = None):
    """Vona et al. (2011) — Eq. 23. Omitted parameters use model defaults."""
    return select("Vona2011", rp=rp, alpha=alpha, gamma=gamma)

def Mueller2011(*, rp: float | None = None):
    """Mueller et al. (2011) — Eqs. 3–4. Omitted parameters use model defaults."""
    return select("Mueller2011", rp=rp)

def Faroughi2015():
    """Faroughi & Huber (2015) — Eq. 49. No editable parameters."""
    return select("Faroughi2015")

def Liu2017(*, eta_r_max: float | None = None, k: float | None = None, n: float | None = None):
    """Liu et al. (2017) — Eq. 6. Omitted parameters use model defaults."""
    return select("Liu2017", eta_r_max=eta_r_max, k=k, n=n)

def Mackenzie1950():
    """Mackenzie (1950) — Eq. 24. No editable parameters."""
    return select("Mackenzie1950")

def Pal2003(*, mode: str | None = None):
    """Pal (2003) — Eq. 21. Omitted parameters use model defaults."""
    return select("Pal2003", mode=mode)

def Mader2013(*, mode: str | None = None):
    """Mader et al. (2013) — Eqs. 28–29. Omitted parameters use model defaults."""
    return select("Mader2013", mode=mode)

def Vona2016(*, alpha: float | None = None, beta: float | None = None):
    """Vona et al. (2016) — Eq. 4. Omitted parameters use model defaults."""
    return select("Vona2016", alpha=alpha, beta=beta)

__all__ = ['Shaw1972', 'HuiZhang2007', 'Giordano2008', 'Vetere2008', 'DiGenova2023', 'Valdivia2023', 'Fanesi2025', 'Valdivia2025', 'Dominijanni2026', 'Stopponi2026', 'Roscoe1952', 'Krieger1959', 'Caricchi2007', 'Costa2009', 'Vona2011', 'Mueller2011', 'Faroughi2015', 'Liu2017', 'Mackenzie1950', 'Pal2003', 'Mader2013', 'Vona2016']
