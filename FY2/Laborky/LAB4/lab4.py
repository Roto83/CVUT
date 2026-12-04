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
# 2. NAČTENÍ DAT Z EXCELU
# =====================================================================
nazev_souboru = "namerena_data_franck_hertz.xlsx"
xls = pd.ExcelFile(nazev_souboru)
teploty_listy = ["180_C", "210_C", "240_C"]

# Načtení odhadované chyby odečtu jednoho minima z listu Souhrn (výchozí 0.05 V)
try:
    df_souhrn = pd.read_excel(xls, sheet_name="Souhrn", header=None)
    delta_max = float(df_souhrn.iloc[12, 1])
    if np.isnan(delta_max):
        delta_max = 0.05
except Exception:
    delta_max = 0.05

vsechny_rozdily_dU = []
data_pro_graf = {}

print("=" * 78)
print("DÍLČÍ VÝSLEDKY PRO JEDNOTLIVÉ TEPLOTY")
print("=" * 78)

for list_nazev in teploty_listy:
    df = pd.read_excel(xls, sheet_name=list_nazev, header=4)
    teplota_str = list_nazev.replace("_", " °")

    # 1) Načtení minim z levé tabulky (prvních 12 datových řádků, sloupec B)
    minima_ug = pd.to_numeric(df.iloc[:12, 1], errors="coerce").dropna().values

    if len(minima_ug) >= 2:
        rozdily = np.diff(minima_ug)
        vsechny_rozdily_dU.extend(rozdily)
        print(f"{teplota_str}: nalezeno {len(minima_ug)} minim -> rozdíly ΔU = {np.round(rozdily, 3)} V | průměr = {np.mean(rozdily):.3f} V")
    elif len(minima_ug) == 1:
        print(f"{teplota_str}: zadáno pouze 1 minimum ({minima_ug[0]:.2f} V) – nelze určit rozdíl ΔU.")
    else:
        print(f"{teplota_str}: zatím nezadána žádná minima.")

    # 2) Načtení bodů křivky z pravé tabulky (sloupce E a F)
    ug_krivka = pd.to_numeric(df.iloc[:60, 4], errors="coerce")
    ia_krivka = pd.to_numeric(df.iloc[:60, 5], errors="coerce")
    platne = ug_krivka.notna() & ia_krivka.notna()

    # Seřazení bodů podle napětí U_G pro čisté vykreslení čáry
    df_krivka = pd.DataFrame({
        "U_G": ug_krivka[platne],
        "I_a": ia_krivka[platne]
    }).sort_values(by="U_G")

    data_pro_graf[teplota_str] = {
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

# Průměrný napěťový rozdíl
dU_prumer = np.mean(rozdily_arr)

# Nejistota typu A (směrodatná odchylka průměru)
u_A = np.sqrt(np.sum((rozdily_arr - dU_prumer) ** 2) / (N * (N - 1)))

# Nejistota typu B (rozdíl dvou nezávislých odečtů minima s mezní chybou delta_max)
u_B_jedne = delta_max / np.sqrt(3)
u_B = np.sqrt(2) * u_B_jedne

# Kombinovaná standardní nejistota u_C(ΔU)
u_C_dU = np.sqrt(u_A ** 2 + u_B ** 2)

# Excitační energie ΔE [eV] a [J]
dE_eV = dU_prumer
u_dE_eV = u_C_dU

dE_J = dE_eV * e
u_dE_J = u_dE_eV * e

# Vlnová délka emitovaného světla λ [nm] a její nejistota
lambda_m = (h * c) / dE_J
lambda_nm = lambda_m * 1e9
u_lambda_nm = lambda_nm * (u_C_dU / dU_prumer)

# Relativní odchylky od tabulkových hodnot [%]
odchylka_dE_pct = ((dE_eV - dE_tab_eV) / dE_tab_eV) * 100
odchylka_lambda_pct = ((lambda_nm - lambda_tab_nm) / lambda_tab_nm) * 100

print("\n" + "=" * 78)
print(f"SOUHRNNÉ VÝSLEDKY (ze všech N = {N} rozdílů minim)")
print("=" * 78)
print(f"Nejistoty ΔU:          u_A = {u_A:.4f} V | u_B = {u_B:.4f} V | u_C = {u_C_dU:.4f} V")
print(f"Excitační energie ΔE:  ({dE_eV:.3f} ± {u_dE_eV:.3f}) eV   | tabulka: {dE_tab_eV:.2f} eV  | odchylka: {odchylka_dE_pct:+.2f} %")
print(f"Excitační energie ΔE:  ({dE_J:.3e} ± {u_dE_J:.3e}) J")
print(f"Vlnová délka λ:        ({lambda_nm:.2f} ± {u_lambda_nm:.2f}) nm   | tabulka: {lambda_tab_nm:.1f} nm | odchylka: {odchylka_lambda_pct:+.2f} %")
print("=" * 78)

# =====================================================================
# 4. VYKRESLENÍ GRAFU A VÝSLEDKOVÉ TABULKY PRO PROTOKOL
# =====================================================================
fig, (ax_graf, ax_tab) = plt.subplots(
    2, 1, figsize=(11, 9.5), gridspec_kw={"height_ratios": [3.2, 1.3]}
)

barvy = {"180 °C": "#1f77b4", "210 °C": "#d62728", "240 °C": "#2ca02c"}
vykresleno_neco = False

for teplota_str, d in data_pro_graf.items():
    barva = barvy.get(teplota_str, "black")
    if len(d["U_G"]) > 0:
        vykresleno_neco = True
        ax_graf.plot(
            d["U_G"], d["I_a"], marker="o", markersize=4.5, linewidth=1.6,
            color=barva, label=f"Závislost $I_a(U_G)$ při {teplota_str}"
        )
        # Zvýraznění zapsaných minim přímo na křivce (interpolací na naměřený průběh)
        if len(d["minima_U"]) > 0 and len(d["U_G"]) >= 2:
            ia_interp = np.interp(d["minima_U"], d["U_G"], d["I_a"])
            ax_graf.plot(
                d["minima_U"], ia_interp, linestyle="none", marker="v",
                markersize=8, markeredgecolor="black", color=barva,
                label=f"Minima ({teplota_str})"
            )

if not vykresleno_neco:
    ax_graf.text(
        0.5, 0.5, "Zatím nejsou vyplněny body křivky $I_a(U_G)$ v pravé tabulce Excelu.",
        ha="center", va="center", transform=ax_graf.transAxes, fontsize=11, color="gray"
    )

ax_graf.set_title("Franckův-Hertzův pokus: Závislost anodového proudu $I_a$ na napětí $U_G$", fontsize=13, fontweight="bold")
ax_graf.set_xlabel("Urychlovací napětí $U_G$ [V]", fontsize=11)
ax_graf.set_ylabel("Anodový proud $I_a$ [nA]", fontsize=11)
ax_graf.grid(True, linestyle=":", alpha=0.75)
if vykresleno_neco:
    ax_graf.legend(loc="upper left", frameon=True)

# Spodní výsledková tabulka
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
plt.show()