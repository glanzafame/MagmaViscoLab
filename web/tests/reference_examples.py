"""MagmaViscoLab 1.1: runnable examples for all 22 models.
Run: python MVL_python_examples.py
These are numerical demonstrations, not experimental validation.
Composition-specific water-only fits use illustrative chemistry; replace with
the relevant experimental melt composition for scientific work.
"""
import math
import magmaviscolab as mvl

assert mvl.__version__ == "1.1"

MELT_CASES = [('Shaw1972',
  {'SiO2': 73.5,
   'TiO2': 0.2,
   'Al2O3': 13.5,
   'FeO': 1.5,
   'Fe2O3': 0.5,
   'MnO': 0.05,
   'MgO': 0.3,
   'CaO': 1.2,
   'Na2O': 4.1,
   'K2O': 4.5,
   'P2O5': 0.05},
  1050.0,
  6.497381502960606),
 ('HuiZhang2007',
  {'SiO2': 58.2,
   'TiO2': 0.9,
   'Al2O3': 17.2,
   'FeO': 5.5,
   'Fe2O3': 1.8,
   'MnO': 0.1,
   'MgO': 3.2,
   'CaO': 6.5,
   'Na2O': 3.5,
   'K2O': 1.8,
   'P2O5': 0.3},
  1050.0,
  5.385342829064419),
 ('Giordano2008',
  {'SiO2': 49.5,
   'TiO2': 1.8,
   'Al2O3': 16.5,
   'FeO': 9.2,
   'Fe2O3': 2.1,
   'MnO': 0.2,
   'MgO': 7.5,
   'CaO': 9.8,
   'Na2O': 2.5,
   'K2O': 0.6,
   'P2O5': 0.3},
  1050.0,
  3.0141427404151964),
 ('Vetere2008',
  {'SiO2': 58.2,
   'TiO2': 0.9,
   'Al2O3': 17.2,
   'FeO': 5.5,
   'Fe2O3': 1.8,
   'MnO': 0.1,
   'MgO': 3.2,
   'CaO': 6.5,
   'Na2O': 3.5,
   'K2O': 1.8,
   'P2O5': 0.3},
  1050.0,
  4.393528758453825),
 ('DiGenova2023',
  {'SiO2': 44.65538353714365,
   'TiO2': 0.19846837127619402,
   'Al2O3': 3.96936742552388,
   'FeO': 7.93873485104776,
   'MnO': 0.09923418563809701,
   'MgO': 37.70899054247686,
   'CaO': 3.96936742552388,
   'Na2O': 0.297702556914291,
   'K2O': 0.09923418563809701,
   'H2O': 1.0635169188172882},
  926.85,
  2.844982823341232),
 ('Valdivia2023',
  {'SiO2': 49.5,
   'TiO2': 1.8,
   'Al2O3': 16.5,
   'FeO': 9.2,
   'Fe2O3': 2.1,
   'MnO': 0.2,
   'MgO': 7.5,
   'CaO': 9.8,
   'Na2O': 2.5,
   'K2O': 0.6,
   'P2O5': 0.3,
   'H2O': 2.5},
  1000.0,
  1.3256869465966825),
 ('Fanesi2025',
  {'SiO2': 49.5,
   'TiO2': 1.8,
   'Al2O3': 16.5,
   'FeO': 9.2,
   'Fe2O3': 2.1,
   'MnO': 0.2,
   'MgO': 7.5,
   'CaO': 9.8,
   'Na2O': 2.5,
   'K2O': 0.6,
   'P2O5': 0.3,
   'H2O': 1.25},
  900.0,
  3.8204770523108125),
 ('Valdivia2025',
  {'SiO2': 64.52395509977828,
   'TiO2': 0.19841585365853676,
   'Al2O3': 17.683982815964526,
   'FeO': 1.6918292682926823,
   'MnO': 0.043223780487805,
   'MgO': 3.16011917960089,
   'CaO': 7.098528270509978,
   'Na2O': 3.7430820399113074,
   'K2O': 1.7060615299334776,
   'P2O5': 0.045623780487805},
  900.0,
  7.877771846312061),
 ('Dominijanni2026',
  {'SiO2': 49.5,
   'TiO2': 1.8,
   'Al2O3': 16.5,
   'FeO': 9.2,
   'Fe2O3': 2.1,
   'MnO': 0.2,
   'MgO': 7.5,
   'CaO': 9.8,
   'Na2O': 2.5,
   'K2O': 0.6,
   'P2O5': 0.3,
   'H2O': 1.295},
  900.0,
  3.260194206384367),
 ('Stopponi2026',
  {'SiO2': 80.81306871796487,
   'Al2O3': 11.180894096439683,
   'Na2O': 4.4695926215606,
   'K2O': 3.536444564034854},
  850.0,
  10.19891079477253)]

for alias, oxides, temperature, expected in MELT_CASES:
    sample = mvl.Sample.from_composition(
        oxides, temperature=temperature, name=alias
    )
    result = mvl.melt(sample, model=alias, calibration="strict")
    value = float(result.loc[0, "log10_eta_m"])
    assert math.isclose(value, expected, abs_tol=1e-9, rel_tol=0)
    print(f"{alias:24s} melt        {value:.9f}")

base = mvl.example()[0]  # 1150 °C, 1.5 wt% H2O, 20 vol% crystals, 10 vol% bubbles

CRYSTAL_CASES = [
    (mvl.Roscoe1952(), 1.4803066733447978),
    (mvl.Krieger1959(phi_m=0.6, intrinsic_viscosity=2.5), 1.4027507122294594),
    (mvl.Caricchi2007(strain_rate=1e-05), 1.4491571265442336),
    (mvl.Costa2009(phi_star=0.591, gamma_exponent=5.76, xi=0.000463), 1.3949209210795233),
    (mvl.Vona2011(rp=6, alpha=0.06, gamma=0.1), 1.766907119968078),
    (mvl.Mueller2011(rp=1), 1.4544918170683883),
    (mvl.Faroughi2015(), 1.4314407159415823),
    (mvl.Liu2017(eta_r_max=10000, k=4, n=3.5), 1.1965099147022558),
]
for model, expected in CRYSTAL_CASES:
    result = mvl.melt_crystals(base, melt="Giordano2008", crystal=model,
                               calibration="strict")
    value = float(result.loc[0, "log10_eta_mc"])
    assert math.isclose(value, expected, abs_tol=1e-9, rel_tol=0)
    print(f"{model.alias:24s} melt+crystals {value:.9f}")

VESICLE_CASES = [
    (mvl.Mackenzie1950(), 1.0594325775983127),
    (mvl.Pal2003(mode='low Ca'), 1.2792020818702254),
    (mvl.Pal2003(mode='high Ca'), 1.0605092357435555),
    (mvl.Mader2013(mode='low Ca'), 1.1843713142066128),
    (mvl.Mader2013(mode='high Ca'), 1.0623513393781456),
    (mvl.Vona2016(alpha=1.47, beta=0.48), 0.6266008915853346),
]
for model, expected in VESICLE_CASES:
    result = mvl.melt_bubbles(base, melt="Giordano2008", vesicle=model,
                              calibration="strict")
    value = float(result.loc[0, "log10_eta_mb"])
    assert math.isclose(value, expected, abs_tol=1e-9, rel_tol=0)
    print(f"{model!r:55s} melt+bubbles {value:.9f}")

print("All 24 examples passed (22 models, both Pal and Mader regimes).")
