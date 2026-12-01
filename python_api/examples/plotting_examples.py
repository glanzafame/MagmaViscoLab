"""Generate three figures and their CSV tables without opening a GUI."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import magmaviscolab as mvl

samples = mvl.example()
r = mvl.plot2d(samples, x='Temperature', start=900, stop=1300, step=10,
               melt=mvl.Giordano2008(), show=False, save='mvl_2d.png', export='mvl_2d.csv')
plt.close(r.figure)
r = mvl.plot3d(samples, x='Temperature', y='H2O', x_range=(900,1300,20),
               y_range=(0,5,.25), melt=mvl.Giordano2008(), show=False,
               save='mvl_3d.png', export='mvl_3d.csv')
plt.close(r.figure)
r = mvl.compare(samples[0], x='Temperature', start=900, stop=1300, step=10,
                models=[mvl.Giordano2008(),mvl.Shaw1972(),mvl.HuiZhang2007()],
                show=False, save='mvl_compare.png', export='mvl_compare.csv')
plt.close(r.figure)
print('Saved three plots and their data tables.')
