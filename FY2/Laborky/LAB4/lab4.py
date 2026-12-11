import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# =====================================================================
# 1. FYZIKÁLNÍ KONSTANTY A TABULKOVÉ HODNOTY (RTUŤ Hg)
# =====================================================================
e = 1.602176634e-19       # Elementární náboj [C]
h = 6.62607015e-34        # Planckova konstanta [J.s]
c = 299792458             # Rychlost světla ve vakuu [m/s]

dE_tab_eV = 4.90          # Tabulková excitační energie Hg [eV]
dE_tab_J = dE_tab_eV * e  # Tabulková excitační energie Hg [J]
lambda_tab_nm = 253.6     # Tabulková vlnová délka emitovaného UV záření [nm]

# =====================================================================
# POMOCNÁ FUNKCE PRO HLADKÉ ZAOBLENÍ KŘIVKY (PCHIP INTERPOLACE)
# =====================================================================
def pchip_interpolace(x, y, x_new):
    """Monotónní kubická Hermitova interpolace pro zaoblení průběhu bez překmitů."""
    if len(x) < 3:
        return np.interp(x_new, x, y)
    h_step = np.diff(x)
    delta = np.diff(y) / h_step
    n = len(x)
    d = np.zeros(n)

    for i in range(1, n - 1):
        if delta[i - 1] * delta[i] > 0:
            w1 = 2 * h_step[i] + h_step[i - 1]
            w2 = h_step[i] + 2 * h_step[i - 1]
            d[i] = (w1 + w2) / (w1 / delta[i - 1] + w2 / delta[i])
        else:
            d[i] = 0.0

    d[0] = ((2 * h_step[0] + h_step[1]) * delta[0] - h_step[0] * delta[1]) / (h_step[0] + h_step[1])
    if d[0] * delta[0] <= 0:
        d[0] = 0.0
    elif (delta[0] * delta[1] < 0) and (abs(d[0]) > 3 * abs(delta[0])):
        d[0] = 3 * delta[0]

    d[-1] = ((2 * h_step[-1] + h_step[-2]) * delta[-1] - h_step[-1] * delta[-2]) / (h_step[-1] + h_step[-2])
    if d[-1] * delta[-1] <= 0:
        d[-1] = 0.0
    elif (delta[-1] * delta[-2] < 0) and (abs(d[-1]) > 3 * abs(delta[-1])):
        d[-1] = 3 * delta[-1]

    idx = np.clip(np.searchsorted(x, x_new) - 1, 0, n - 2)
    t = (x_new - x[idx]) / h_step[idx]
    t2 = t * t
    t3 = t2 * t

    h00 = 2 * t3 - 3 * t2 + 1
    h10 = t3 - 2 * t2 + t
    h01 = -2 * t3 + 3 * t2
    h11 = t3 - t2

    return h00 * y[idx] + h10 * h_step[idx] * d[idx] + h01 * y[idx + 1] + h11 * h_step[idx] * d[idx + 1]

# =====================================================================
# 2. NAČTENÍ DAT Z EXCELU
# =====================================================================
nazev_souboru = "namerena_data_franck_hertz.xlsx"
xls = pd.ExcelFile(nazev_souboru)

teploty_listy = sorted(
    [s for s in xls.sheet_names if s.endswith("_C")],
    key=lambda x: float(x.replace("_C", ""))
)

if not teploty_listy:
    raise ValueError("V Excelu nebyly nalezeny žádné listy s teplotou (např. '180_C', '210_C', '240_C').")

try:
    df_souhrn = pd.read_excel(xls, sheet_name="Souhrn", header=None)
    delta_max = float(df_souhrn.iloc[12, 1])
    if np.isnan(delta_max):
        delta_max = 0.05
except Exception:
    delta_max = 0.05

vsechny_rozdily_dU = []
data_teplot = {}

print("=" * 80)
print("DÍLČÍ VÝSLEDKY PRO JEDNOTLIVÉ TEPLOTY")
print("=" * 80)

for list_nazev in teploty_listy:
    df = pd.read_excel(xls, sheet_name=list_nazev, header=4)
    teplota_str = list_nazev.replace("_", " °")

    # 1) Načtení poloh minim z levé tabulky (sloupec B)
    minima_ug = pd.to_numeric(df.iloc[:12, 1], errors="coerce").dropna().values

    if len(minima_ug) >= 2:
        rozdily = np.diff(minima_ug)
        vsechny_rozdily_dU.extend(rozdily)
        print(
            f"{teplota_str}: {len(minima_ug)} minim ({np.round(minima_ug, 2)} V)\n"
            f"   -> rozdíly ΔU = {np.round(rozdily, 3)} V | dílčí průměr = {np.mean(rozdily):.3f} V"
        )
    elif len(minima_ug) == 1:
        print(f"{teplota_str}: zadáno pouze 1 minimum ({minima_ug[0]:.2f} V) – nelze určit rozdíl ΔU.")
    else:
        print(f"{teplota_str}: zatím nezadána žádná minima.")

    # 2) Načtení bodů celé křivky z pravé tabulky (sloupce E a F)
    ug_krivka = pd.to_numeric(df.iloc[:60, 4], errors="coerce")
    ia_krivka = pd.to_numeric(df.iloc[:60, 5], errors="coerce")
    platne = ug_krivka.notna() & ia_krivka.notna()

    # Seřazení a sloučení případných duplicitních napětí pro hladkou interpolaci
    df_krivka = (
        pd.DataFrame({"U_G": ug_krivka[platne], "I_a": ia_krivka[platne]})
        .groupby("U_G", as_index=False)
        .mean()
        .sort_values(by="U_G")
    )

    data_teplot[teplota_str] = {
        "U_G": df_krivka["U_G"].values,
        "I_a": df_krivka["I_a"].values,
        "minima_U": minima_ug
    }

# =====================================================================
# 3. CELKOVÝ VÝPOČET ΔE, λ, NEJISTOT A ODCHYLEK OD TABULEK
# =====================================================================
rozdily_arr = np.array(vsechny_rozdily_dU)
N = len(rozdily_arr)

if N < 2:
    raise ValueError("V tabulce není dostatek naměřených minim (potřeba jsou alespoň 2 rozdíly ΔU).")

dU_prumer = np.mean(rozdily_arr)
u_A = np.sqrt(np.sum((rozdily_arr - dU_prumer) ** 2) / (N * (N - 1)))

u_B_jedne = delta_max / np.sqrt(3)
u_B = np.sqrt(2) * u_B_jedne
u_C_dU = np.sqrt(u_A ** 2 + u_B ** 2)

dE_eV = dU_prumer
u_dE_eV = u_C_dU

dE_J = dE_eV * e
u_dE_J = u_dE_eV * e

lambda_m = (h * c) / dE_J
lambda_nm = lambda_m * 1e9
u_lambda_nm = lambda_nm * (u_C_dU / dU_prumer)

odchylka_dE_pct = ((dE_eV - dE_tab_eV) / dE_tab_eV) * 100
odchylka_lambda_pct = ((lambda_nm - lambda_tab_nm) / lambda_tab_nm) * 100

print("\n" + "=" * 80)
print(f"SOUHRNNÉ VÝSLEDKY (ze všech N = {N} rozdílů minim)")
print("=" * 80)
print(f"Nejistoty ΔU:          u_A = {u_A:.4f} V | u_B = {u_B:.4f} V | u_C = {u_C_dU:.4f} V")
print(f"Excitační energie ΔE:  ({dE_eV:.3f} ± {u_dE_eV:.3f}) eV   | tabulka: {dE_tab_eV:.2f} eV  | odchylka: {odchylka_dE_pct:+.2f} %")
print(f"Excitační energie ΔE:  ({dE_J:.3e} ± {u_dE_J:.3e}) J")
print(f"Vlnová délka λ:        ({lambda_nm:.2f} ± {u_lambda_nm:.2f}) nm   | tabulka: {lambda_tab_nm:.1f} nm | odchylka: {odchylka_lambda_pct:+.2f} %")
print("=" * 80)

# =====================================================================
# 4. VYKRESLENÍ GRAFU (ZAOBLENÝ PRŮBĚH + SROVNÁNÍ MINIM) A TABULKY
# =====================================================================
fig, (ax_graf, ax_min, ax_tab) = plt.subplots(
    3, 1, figsize=(11, 10.5), gridspec_kw={"height_ratios": [3.2, 1.15, 1.35]}
)

paleta = ["#1f77b4", "#d62728", "#2ca02c", "#9467bd"]
barvy = {t: paleta[i % len(paleta)] for i, t in enumerate(data_teplot.keys())}

# --- HORNÍ GRAF: Zaoblená charakteristika Ia(UG) ---
vykreslena_krivka = False
for teplota_str, d in data_teplot.items():
    if len(d["U_G"]) >= 2:
        vykreslena_krivka = True
        barva = barvy[teplota_str]

        # Hladké zaoblené proložení naměřených bodů
        ug_hladke = np.linspace(d["U_G"].min(), d["U_G"].max(), 500)
        ia_hladke = pchip_interpolace(d["U_G"], d["I_a"], ug_hladke)

        ax_graf.plot(
            ug_hladke, ia_hladke, linewidth=1.8,
            color=barva, label=f"Proložený průběh $I_a(U_G)$ při {teplota_str}"
        )
        ax_graf.plot(
            d["U_G"], d["I_a"], linestyle="none", marker="o", markersize=4.5,
            color=barva, alpha=0.85, label=f"Naměřené body ({teplota_str})"
        )

        # Zvýraznění minim barvou příslušné závislosti (bez textových popisků)
        if len(d["minima_U"]) > 0:
            ia_min = pchip_interpolace(d["U_G"], d["I_a"], d["minima_U"])
            ax_graf.plot(
                d["minima_U"], ia_min, linestyle="none", marker="v",
                markersize=9, markeredgecolor="black", color=barva, zorder=5,
                label=f"Odečtená minima ({teplota_str})"
            )

if not vykreslena_krivka:
    ax_graf.text(
        0.5, 0.5, "Zatím nejsou vyplněny body křivky $I_a(U_G)$ v pravé tabulce Excelu.",
        ha="center", va="center", transform=ax_graf.transAxes, fontsize=11, color="gray"
    )

ax_graf.set_title("Franckův-Hertzův pokus: Závislost anodového proudu $I_a$ na napětí $U_G$", fontsize=13, fontweight="bold")
ax_graf.set_ylabel("Anodový proud $I_a$ [nA]", fontsize=11)
ax_graf.grid(True, linestyle=":", alpha=0.75)
if vykreslena_krivka:
    ax_graf.legend(loc="upper left", frameon=True)

# --- PROSTŘEDNÍ PÁS: Porovnání poloh minim napříč všemi třemi teplotami ---
teploty_seznam = list(data_teplot.keys())
for idx, teplota_str in enumerate(teploty_seznam):
    mins = data_teplot[teplota_str]["minima_U"]
    barva = barvy[teplota_str]
    ax_min.axhline(idx, color="#CBD5E1", linewidth=1, zorder=1)
    if len(mins) > 0:
        ax_min.plot(
            mins, np.full_like(mins, idx), linestyle="none", marker="D",
            markersize=7.5, markeredgecolor="black", color=barva, zorder=3
        )
        for u_val in mins:
            ax_min.annotate(
                f"{u_val:.2f}",
                xy=(u_val, idx),
                xytext=(0, 7),
                textcoords="offset points",
                ha="center", va="bottom", fontsize=8, color="#1E293B"
            )

ax_min.set_yticks(range(len(teploty_seznam)))
ax_min.set_yticklabels(teploty_seznam, fontsize=10, fontweight="bold")
ax_min.set_ylim(-0.6, len(teploty_seznam) - 0.25)
ax_min.set_xlim(ax_graf.get_xlim())
ax_min.set_xlabel("Urychlovací napětí $U_G$ [V]", fontsize=11)
ax_min.set_title("Porovnání poloh minim $U_{G,\\min}$ [V] pro všechny měřené teploty", fontsize=10.5, fontweight="bold", pad=6)
ax_min.grid(True, axis="x", linestyle=":", alpha=0.75)

# --- SPODNÍ TABULKA: Souhrnné výsledky pro protokol ---
ax_tab.axis("tight")
ax_tab.axis("off")

sloupce = ["Veličina", "Experimentální hodnota", "Tabulková hodnota", "Odchylka [%]"]
radky_tabulky = [
    ["Excitační energie $\\Delta E$ [eV]", f"{dE_eV:.3f} ± {u_dE_eV:.3f}", f"{dE_tab_eV:.2f}", f"{odchylka_dE_pct:+.2f} %"],
    ["Excitační energie $\\Delta E$ [J]", f"({dE_J*1e19:.3f} ± {u_dE_J*1e19:.3f}) · 10⁻¹⁹", f"{dE_tab_J*1e19:.3f} · 10⁻¹⁹", f"{odchylka_dE_pct:+.2f} %"],
    ["Vlnová délka $\\lambda$ [nm]", f"{lambda_nm:.2f} ± {u_lambda_nm:.2f}", f"{lambda_tab_nm:.1f}", f"{odchylka_lambda_pct:+.2f} %"],
]

tabulka = ax_tab.table(cellText=radky_tabulky, colLabels=sloupce, loc="center", cellLoc="center")
tabulka.auto_set_font_size(False)
tabulka.set_fontsize(10.5)
tabulka.scale(1, 1.75)

for (row, col), cell in tabulka.get_celld().items():
    if row == 0:
        cell.set_text_props(weight="bold", color="white")
        cell.set_facecolor("#1B365D")
    else:
        cell.set_facecolor("#F8FAFC" if row % 2 == 1 else "#EDF2F7")

plt.tight_layout()
plt.savefig("graf_franck_hertz.png", dpi=300, bbox_inches="tight")
plt.show()