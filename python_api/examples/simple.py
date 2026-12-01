"""Simple example: calculate all six outputs for the three desktop template samples."""
import magmaviscolab as mvl

samples = mvl.example()
results = mvl.calculate(
    samples,
    melt=mvl.Giordano2008(),
    crystal=mvl.Vona2011(rp=6, alpha=.06, gamma=.1),
    vesicle=mvl.Mader2013(mode='low Ca'),
    calibration='strict',
)
columns = ['Sample', 'log10_eta_m', 'log10_eta_mc', 'log10_eta_mb',
           'log10_eta_mcb', 'eta_r_c', 'eta_r_b']
print(results[columns].round(6).to_string(index=False))
# To save the complete numerical results and provenance:
# results.to_excel('results.xlsx', index=False)
# results.to_csv('results.csv', index=False)
