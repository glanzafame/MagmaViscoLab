"""Model documentation transcribed from the supplied MVL User Guide (chapter 4)."""
CATALOG = {'Shaw1972': {'name': 'Shaw (1972)',
              'group': 'melt',
              'equations': 'Eq. 3',
              'field_of_application': 'Historical model for anhydrous and hydrous natural basaltic to '
                                      'rhyolitic silicate melts. Calibration domain: 0–12 wt% H2O; 40–80 '
                                      'mol% SiO2.',
              'symbols': 'ηp = viscosity in poise; s = composition-dependent mean slope of the Arrhenius '
                         'viscosity curve, calculated from oxide composition; T in K.'},
 'HuiZhang2007': {'name': 'Hui & Zhang (2007)',
                  'group': 'melt',
                  'equations': 'Eq. 4',
                  'field_of_application': 'General model for anhydrous and hydrous silicate melts. '
                                          'Calibration domain: 0–12.3 wt% H2O.',
                  'symbols': 'A, B, C, D = composition-dependent coefficients from Eq. 12; T in K.'},
 'Giordano2008': {'name': 'Giordano et al. (2008)',
                  'group': 'melt',
                  'equations': 'Eq. 1',
                  'field_of_application': 'Broad model for anhydrous and hydrous natural basaltic to '
                                          'rhyolitic silicate melts. Calibration domain: 0–8 wt% H2O; '
                                          '245–1705 °C.',
                  'symbols': 'B, C = composition-dependent parameters from Eqs. 2–3; T in K.'},
 'Vetere2008': {'name': 'Vetere et al. (2008)',
                'group': 'melt',
                'equations': 'Eq. 4',
                'field_of_application': 'Anhydrous and hydrous, iron-bearing andesitic melts, calibrated on '
                                        'the Unzen andesite. Calibration domain: 0–6.2 wt% H2O; Fe2+/Fetot > '
                                        '0.3. Model constraints: T > 353.09 °C.',
                'symbols': 'R = Fe2+/Fetot; w = H2O in wt%; T in K.'},
 'DiGenova2023': {'name': 'Di Genova et al. (2023)',
                  'group': 'melt',
                  'equations': 'Eq. 1',
                  'field_of_application': 'Anhydrous and hydrous peridotite melts. Calibration domain: 0–12 '
                                          'mol% H2O.',
                  'symbols': 'XH₂O = dissolved water in mol%; Tg = glass transition temperature from the '
                             'Schneider relation (Eqs. 11–12); m = fragility; T and Tg in K.'},
 'Valdivia2023': {'name': 'Valdivia et al. (2023)',
                  'group': 'melt',
                  'equations': 'Eq. 5',
                  'field_of_application': 'Composition-specific model for nanolite-free anhydrous and '
                                          'hydrous Stromboli basalt. Intended for the investigated Stromboli '
                                          'composition. Calibration domain: 0–10 wt% H2O.',
                  'symbols': 'Tg = glass transition temperature from the Schneider relation (Eqs. 8–9); m = '
                             'fragility (40.7); T and Tg in K.'},
 'Fanesi2025': {'name': 'Fanesi et al. (2025)',
                'group': 'melt',
                'equations': 'Eq. 8',
                'field_of_application': 'Anhydrous and hydrous tephriphonolitic melts, calibrated on '
                                        'Pozzolane Nere from Colli Albani. Calibration domain: 0–5 wt% H2O.',
                'symbols': 'w = H2O in wt%; XH₂O = H2O in mol%; Tg = glass transition temperature from the '
                           'Schneider relation (Eqs. 10–11); m = fragility; T and Tg in K.'},
 'Valdivia2025': {'name': 'Valdivia et al. (2025)',
                  'group': 'melt',
                  'equations': 'Eq. 5',
                  'field_of_application': 'Anhydrous andesitic melts along the AND0–AND100 transition-metal '
                                          'series derived from Sakurajima andesite.',
                  'symbols': 'TM = transition-metal coordinate along the AND0–AND100 series; m = fragility. '
                             'T and Tg in K in the viscosity equation; the auxiliary relation gives Tg in '
                             '°C.'},
 'Dominijanni2026': {'name': 'Dominijanni et al. (2026)',
                     'group': 'melt',
                     'equations': 'Eq. 6',
                     'field_of_application': 'Anhydrous and hydrous phonotephritic melts calibrated on the '
                                             'Somma-Vesuvius 472 CE Pollena eruption. Calibration domain: '
                                             '0–5.18 wt% H2O.',
                     'symbols': 'w = H2O in wt%; XH₂O = H2O in mol%; Tg = glass transition temperature from '
                                'the Schneider relation (Eq. 8); m = fragility; T and Tg in K.'},
 'Stopponi2026': {'name': 'Stopponi et al. (2026)',
                  'group': 'melt',
                  'equations': 'Eq. 4',
                  'field_of_application': 'Anhydrous metaluminous to peralkaline haplogranitic melts, '
                                          'especially Na2O-enriched rhyolitic melts. Calibration domain: '
                                          'excess-alkali range −0.15 to 17.93 mol%.',
                  'symbols': 'x = excess alkalis in mol%; A = high-temperature logarithmic viscosity limit; '
                             'm = fragility; T and Tg in K; anhydrous model.'},
 'Roscoe1952': {'name': 'Roscoe (1952)',
                'group': 'crystal',
                'equations': 'Eq. 3',
                'field_of_application': 'Non-Newtonian particle-bearing suspensions. Model constraints: Φc < '
                                        '74.07 vol%.',
                'symbols': 'φc = crystal volume fraction.'},
 'Krieger1959': {'name': 'Krieger & Dougherty (1959)',
                 'group': 'crystal',
                 'equations': 'Eq. 27',
                 'field_of_application': 'Non-Newtonian particle-bearing suspensions. Model constraints: Φc '
                                         '< 60 vol% (default packing fraction).',
                 'symbols': 'v = Φc (crystal volume fraction); p = Φm (maximum packing fraction); η = '
                            'intrinsic viscosity.'},
 'Caricchi2007': {'name': 'Caricchi et al. (2007)',
                  'group': 'crystal',
                  'equations': 'Eq. 3',
                  'field_of_application': 'Non-Newtonian particle-bearing suspensions. Calibration domain: '
                                          'Φc < 80 vol%; strain rate 10−7–0.316 s−1.',
                  'symbols': 'φmax = maximum packing fraction; φm = φmax; ϕ = normalized crystal fraction; α '
                             '= parameter controlling the transition function; δ = exponent controlling the '
                             'viscosity increase at high crystal fractions; γ = exponent controlling '
                             'transition sharpness. In MVL, φmax, δ, α and γ are calculated from strain rate '
                             '(Eqs. 6–9, respectively); the coefficient 2.5 is fixed.'},
 'Costa2009': {'name': 'Costa et al. (2009)',
               'group': 'crystal',
               'equations': 'Eqs. 1–2',
               'field_of_application': 'Non-Newtonian particle-bearing suspensions. Calibration domain: Φc < '
                                       '80 vol%.',
               'symbols': 'φ* = critical solid fraction; ϕ = normalized crystal fraction; ξ = parameter '
                          'controlling viscosity around the transition; γ = sharpness of the transition; δ = '
                          'controls the high-solid-fraction viscosity increase. In the supplied MVL code, B '
                          '= 2.5 and δ = 13 − γ; φ*, ξ and γ are adjustable.'},
 'Vona2011': {'name': 'Vona et al. (2011)',
              'group': 'crystal',
              'equations': 'Eq. 23',
              'field_of_application': 'Calibrated on crystal-bearing basaltic magmas from Stromboli and '
                                      'Etna. Calibration domain: 6 ≤ Φc ≤ 27 vol%; 5.57 ≤ R ≤ 7.25; '
                                      '0.02–4.26 s−1 γ̇.',
              'symbols': 'R = crystal aspect ratio; γ̇ = strain rate (s−1); α = empirical shear-thinning '
                         'parameter; φm = maximum packing fraction; φc = crystal volume fraction.'},
 'Mueller2011': {'name': 'Mueller et al. (2011)',
                 'group': 'crystal',
                 'equations': 'Eqs. 3–4',
                 'field_of_application': 'Monodisperse suspensions of solid particles. Calibration domain: '
                                         '0.04 ≤ rp ≤ 22. Model constraints: Φc/Φm ≤ 0.7.',
                 'symbols': 'Kr = relative consistency; rp = crystal aspect ratio; φm = maximum packing '
                            'fraction; φc = crystal volume fraction. The relative consistency is used as a '
                            'proxy for relative viscosity.'},
 'Faroughi2015': {'name': 'Faroughi & Huber (2015)',
                  'group': 'crystal',
                  'equations': 'Eq. 49',
                  'field_of_application': 'General low-Reynolds-number suspensions of deformable particles. '
                                          'Model constraints: Φc < 63.7 vol%.',
                  'symbols': 'φc = crystal volume fraction; φm = maximum packing fraction.'},
 'Liu2017': {'name': 'Liu et al. (2017)',
             'group': 'crystal',
             'equations': 'Eq. 6',
             'field_of_application': 'Model for heterogeneous silicate melts over 0 ≤ Φc ≤ 100 vol% (general '
                                     'MVL phase-fraction restrictions still apply).',
             'symbols': 'ηr,max = maximum relative viscosity; k = parameter controlling the critical solid '
                        'fraction associated with formation of a rigid particle framework; n = parameter '
                        'controlling the onset and shape of the rheological transition; φc = crystal volume '
                        'fraction.'},
 'Mackenzie1950': {'name': 'Mackenzie (1950)',
                   'group': 'vesicle',
                   'equations': 'Eq. 24',
                   'field_of_application': 'Theoretical model describing viscosity reduction with increasing '
                                           'vesicle content. Model constraints: Φb < 60 vol%.',
                   'symbols': 'φb = vesicle volume fraction.'},
 'Pal2003': {'name': 'Pal (2003)',
             'group': 'vesicle',
             'equations': 'Eq. 21',
             'field_of_application': 'Model for bubble-bearing melts accounting for spherical (low Ca) and '
                                     'deformed (high Ca) bubble regimes. Model constraints: Φb < Φm.',
             'symbols': 'φmb = packing volume fraction of undeformed bubbles; φb = vesicle volume fraction; '
                        'q = auxiliary factor; Ca = capillary number.'},
 'Mader2013': {'name': 'Mader et al. (2013)',
               'group': 'vesicle',
               'equations': 'Eqs. 28–29',
               'field_of_application': 'Model describing the effect of spherical (low Ca) and deformed (high '
                                       'Ca) bubbles on magma viscosity.',
               'symbols': 'φb = vesicle volume fraction; Ca = capillary number. Low Ca corresponds to '
                          'spherical bubbles; high Ca to deformed bubbles.'},
 'Vona2016': {'name': 'Vona et al. (2016)',
              'group': 'vesicle',
              'equations': 'Eq. 4',
              'field_of_application': 'Empirical model describing viscosity reduction with increasing '
                                      'vesicle content in bubble-rich magmas. Calibration domain: Φb ≤ 66 '
                                      'vol%.',
              'symbols': 'α and β = empirical fitting parameters; φb = vesicle volume fraction.'}}
