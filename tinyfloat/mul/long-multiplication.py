import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

plt.rcParams['mathtext.fontset'] = 'cm'

high, low = 'teal', 'orangered'      # these parts go to the upper / lower 24 bits of the product

fig = plt.figure(figsize=(10, 4.1))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(-1.55, 4.15)
ax.set_ylim(-6.0, 1.05)
ax.axis('off')

def text(x, y, string, **kwargs):
    ax.text(x, y-.03, string, va='center', **{'ha':'center', 'fontsize':19, **kwargs})

def box(x, y, width, string, color): # the unit of width is 12 bits, i.e. one base 4096 digit
    ax.add_patch(Rectangle((x, y-.4), width, .8, facecolor=color, alpha=.15, linewidth=0))
    ax.add_patch(Rectangle((x, y-.4), width, .8, fill=False, edgecolor=color, linewidth=1.5))
    text(x + width/2, y, string)

for i in range(5):                   # column borders
    text(i, .72, f'$2^{{{48-12*i}}}$', fontsize=16)
    if i!=2: ax.plot([i, i], [.4, -3.6], color='lightgray', linewidth=1, zorder=0)
ax.plot([2, 2], [.4, -4.1], color='black', linewidth=1.5, linestyle=(0, (4, 3)), zorder=0)

box(2,  0, 2, r'$\mathtt{lolo}$',    low)
box(1, -1, 1, r'$h(\mathtt{hilo})$', high)
box(2, -1, 1, r'$l(\mathtt{hilo})$', low)
box(1, -2, 1, r'$h(\mathtt{lohi})$', high)
box(2, -2, 1, r'$l(\mathtt{lohi})$', low)
box(0, -3, 2, r'$\mathtt{hihi}$',    high)

text(-.15,  0, r'$l(a_m)\,l(b_m)$', ha='right')
text(-.15, -1, r'$h(a_m)\,l(b_m)$', ha='right')
text(-.15, -2, r'$l(a_m)\,h(b_m)$', ha='right')
text(-.15, -3, r'$h(a_m)\,h(b_m)$', ha='right')

ax.plot([-1.45, 4], [-3.7, -3.7], color='black', linewidth=1.5)

text(-.15, -4.45, r'$a_m\,b_m$', ha='right')
box(0, -4.45, 2, r'$\mathtt{mantissa}$',       high)
box(2, -4.45, 2, r'$\mathtt{mantissa\_low}$',  low)

ax.annotate('', xy=(1.5, -4.92), xytext=(2.5, -4.92), arrowprops=dict(arrowstyle='-|>', color='black', linewidth=1.5, connectionstyle='arc3,rad=-.3', mutation_scale=16))
text(2, -5.62, r'$\mathrm{carry}$')

plt.savefig('long-multiplication.svg', transparent=True)
