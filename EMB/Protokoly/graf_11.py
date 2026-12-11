import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np

# Parametry prstencového vzorku a obvodu
N1 = 35                 # Počet závitů primárního vinutí [-]
D1 = 80e-3              # Vnější průměr [m]
D2 = 45e-3              # Vnitřní průměr [m]
R4 = 1.0                # Snímací rezistor [Ohm]
mu0 = 4 * np.pi * 1e-7  # Permeabilita vakua [H/m]

# Střední délka magnetické siločáry [m]
ls = np.pi * (D1 + D2) / 2

# Naměřená data
Bm = np.array([0.7, 1.0, 1.4, 1.7])             # Maximální indukce [T]
U_R4_pp = np.array([0.200, 0.246, 0.437, 2.710]) # Úbytek napětí vrchol-vrchol [V]

# Výpočet I1m, Hm a relativní amplitudové permeability mu_ra
I1m = U_R4_pp / (2 * R4)
Hm = (N1 * I1m) / ls
mu_a = Bm / Hm
mu_ra = mu_a / mu0

# Vykreslení grafu
plt.figure(figsize=(8.5, 5))

plt.plot(Bm, mu_ra, marker='o', linestyle='-', color='#1f77b4',
         linewidth=2, markersize=7, label=r'$\mu_{ra} = f(B_m)$')

# Popisky hodnot přímo k jednotlivým bodům
offsets = [(0, 10), (0, 10), (12, 5), (-12, 10)]
for x, y, (dx, dy) in zip(Bm, mu_ra, offsets):
    plt.annotate(f'{y:,.0f}'.replace(',', ' '),
                 xy=(x, y), xytext=(dx, dy),
                 textcoords='offset points', ha='center', fontsize=9.5,
                 fontweight='medium', color='#1a1a1a')

# Popisky os a název grafu
plt.title('Závislost relativní amplitudové permeability na magnetické indukci', fontsize=12, pad=12)
plt.xlabel('Maximální magnetická indukce $B_m$ [T]', fontsize=11)
plt.ylabel('Relativní amplitudová permeabilita $\mu_{ra}$ [-]', fontsize=11)

# Formátování os a mřížky
plt.xlim(0.55, 1.85)
plt.ylim(0, 42000)
plt.xticks(np.arange(0.6, 1.81, 0.2))
plt.gca().yaxis.set_major_formatter(ticker.FuncFormatter(lambda val, pos: f'{int(val):,}'.replace(',', ' ')))

plt.grid(True, linestyle='--', alpha=0.6)
plt.legend(loc='upper right', framealpha=0.95)

plt.tight_layout()
plt.savefig('amplitudova_permeabilita.png', dpi=300)
plt.show()