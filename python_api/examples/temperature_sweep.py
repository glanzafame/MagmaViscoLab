"""Run a temperature sweep with a single calculator; write CSV to stdout."""
from dataclasses import replace
import csv
import sys
from magmaviscolab import Calculator
from basic import sample, melt, crystal, bubble

calc = Calculator('strict')
writer = csv.writer(sys.stdout, lineterminator='\n')
writer.writerow(['temperature_C', 'log10_eta_m', 'log10_eta_mc', 'log10_eta_mb', 'log10_eta_mcb'])
for temperature in range(1000, 1251, 25):
    s = replace(sample, temperature=temperature)
    r = calc.calculate(s, **melt, **crystal, **bubble)
    writer.writerow([temperature, *(r[k] for k in ('log10_eta_m','log10_eta_mc','log10_eta_mb','log10_eta_mcb'))])
