"""Example: independent outputs and the full multiphase calculation."""
import magmaviscolab as mvl

sample = mvl.Sample.from_composition({
    'SiO2': 49.5, 'TiO2': 1.8, 'Al2O3': 16.5, 'FeO': 9.2,
    'Fe2O3': 2.1, 'MnO': 0.2, 'MgO': 7.5, 'CaO': 9.8,
    'Na2O': 2.5, 'K2O': 0.6, 'P2O5': 0.3, 'H2O': 1.5,
}, temperature=1150, crystals=20, vesicles=10, name='Basalt')

melt = dict(melt_model='Giordano et al. (2008)')
crystal = dict(crystal_model='Vona et al. (2011)',
               crystal_parameters={'rp': 6.0, 'alpha': 0.06, 'gamma': 0.1})
bubble = dict(vesicle_model='Mader et al. (2013)',
              vesicle_parameters={'mode': 'low Ca (spherical vesicles)'})

if __name__ == '__main__':
    result = mvl.calculate_all(sample, **melt, **crystal, **bubble, calibration_policy='strict')
    for key, value in result.items():
        if key != 'calibration':
            print(f'{key}: {value:.12g}')
    print('Calibration:', result['calibration']['status'])
    print('Effective viscosity (Pa s):', 10**result['log10_eta_mcb'])
    assert mvl.melt_viscosity(sample, **melt)['log10_eta_m'] == result['log10_eta_m']
    assert mvl.melt_crystal_viscosity(sample, **melt, **crystal)['log10_eta_mc'] == result['log10_eta_mc']
    assert mvl.melt_bubble_viscosity(sample, **melt, **bubble)['log10_eta_mb'] == result['log10_eta_mb']
    assert mvl.magma_viscosity(sample, **melt, **crystal, **bubble)['log10_eta_mcb'] == result['log10_eta_mcb']
