import numpy as np
import matplotlib.pyplot as plt
from scipy import constants as const
from scipy.integrate import quad

# 1. Fyzikální parametry (vzácné plyny při pokojové teplotě 20 °C)
T = 293.15  # termodynamická teplota [K]
gases = [
    {"label": r"$\mathrm{He}\ (4{,}00\ \mathrm{g/mol})$", "M": 4.0026, "color": "#1f77b4"},
    {"label": r"$\mathrm{Ne}\ (20{,}18\ \mathrm{g/mol})$", "M": 20.1797, "color": "#ff7f0e"},
    {"label": r"$\mathrm{Ar}\ (39{,}95\ \mathrm{g/mol})$", "M": 39.9480, "color": "#2ca02c"},
    {"label": r"$\mathrm{Xe}\ (131{,}29\ \mathrm{g/mol})$", "M": 131.293, "color": "#9467bd"},
]

def maxwell_boltzmann(v: np.ndarray | float, T_val: float, mass: float) -> np.ndarray | float:
    """Přesná hustota pravděpodobnosti Maxwellova-Boltzmannova rozdělení [s/m]."""
    prefactor = 4.0 * np.pi * (mass / (2.0 * np.pi * const.k * T_val)) ** 1.5
    return prefactor * (v ** 2) * np.exp(-mass * (v ** 2) / (2.0 * const.k * T_val))

# Dynamický rozsah osy x podle nejlehčího plynu (He)
m_lightest = min(g["M"] for g in gases) * const.u
v_rms_max = np.sqrt(3.0 * const.k * T / m_lightest)
v = np.linspace(0, 2.5 * v_rms_max, 2500)

# 2. Nastavení publikační kvality grafu
plt.rcParams.update({
    "font.size": 11,
    "axes.labelsize": 12,
    "axes.titlesize": 13,
    "legend.fontsize": 10,
    "xtick.direction": "in",
    "ytick.direction": "in",
    "mathtext.fontset": "cm",
})

fig, ax = plt.subplots(figsize=(8.8, 5.4), dpi=150)

# 3. Vykreslení křivek pro jednotlivé plyny
for gas in gases:
    m = gas["M"] * const.u
    pdf = maxwell_boltzmann(v, T, m)
    
    # Ověření normování plochy pod křivkou
    integral, _ = quad(maxwell_boltzmann, 0, np.inf, args=(T, m))
    assert np.isclose(integral, 1.0, rtol=1e-7), f"Chyba normování pro {gas['label']}"
    
    ax.plot(v, pdf * 1e3, color=gas["color"], lw=2.0, label=gas["label"])
    ax.fill_between(v, pdf * 1e3, color=gas["color"], alpha=0.08)

# 4. Vyznačení charakteristických rychlostí pro referenční Argon (Ar)
m_ref = 39.9480 * const.u
v_p = np.sqrt(2.0 * const.k * T / m_ref)               # nejpravděpodobnější rychlost (~349 m/s)
v_mean = np.sqrt(8.0 * const.k * T / (np.pi * m_ref))  # střední rychlost (~394 m/s)
v_rms = np.sqrt(3.0 * const.k * T / m_ref)             # střední kvadratická rychlost (~428 m/s)

char_speeds = [
    (v_p, r"$v_p$", "--", (680, 3.15)),
    (v_mean, r"$\langle v \rangle$", "-.", (680, 2.65)),
    (v_rms, r"$v_{\mathrm{rms}}$", ":", (680, 2.15)),
]

for speed, label, ls, text_pos in char_speeds:
    y_val = maxwell_boltzmann(speed, T, m_ref) * 1e3
    ax.vlines(speed, 0, y_val, color="#222222", linestyle=ls, linewidth=1.25)
    ax.plot(speed, y_val, "o", color="#2ca02c", markeredgecolor="#222222", markersize=4.5, zorder=5)
    ax.annotate(
        rf"{label} = {speed:.0f} $\mathrm{{m/s}}\ (\mathrm{{Ar}}$)",
        xy=(speed, y_val),
        xytext=text_pos,
        fontsize=9.5,
        arrowprops=dict(arrowstyle="->", color="#555555", lw=0.85, connectionstyle="arc3,rad=-0.08"),
    )

# 5. Popisky, mřížka a formátování
ax.set_title(rf"Marian Frýba - Maxwellovo–Boltzmannovo rozdělení pro rychlosti vzácných plynů ($T = {T:.2f}\ \mathrm{{K}}$)", pad=12)
ax.set_xlabel(r"Velikost rychlosti $v\ [\mathrm{m\cdot s^{-1}}]$")
ax.set_ylabel(r"Hustota pravděpodobnosti $f(v)\ [10^{-3}\ \mathrm{s\cdot m^{-1}}]$")

ax.set_xlim(0, v[-1])
ax.set_ylim(0, None)
ax.grid(True, linestyle="--", alpha=0.35)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.legend(title="Plyn (molární hmotnost)", frameon=True, facecolor="white", framealpha=0.92)

plt.tight_layout()
plt.show()