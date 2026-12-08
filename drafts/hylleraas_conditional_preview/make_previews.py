"""Standalone conditional-density previews; same basis and Hamiltonian as the book."""
import os
os.environ.setdefault('MPLCONFIGDIR', '/tmp/hylleraas-mpl')
import json, math
from pathlib import Path
import numpy as np
import sympy as sp
from scipy.linalg import eigh
from scipy.optimize import minimize_scalar
from scipy.special import roots_laguerre, roots_legendre
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm, TwoSlopeNorm

OUT=Path(__file__).resolve().parent
s,t,u,z=sp.symbols('s t u z', real=True)
polys=[sp.Integer(1),u,t*t,s,s*s,u*u,u*s,t*t*u,u**3,t*t*u*u]
measure=u*(s*s-t*t) # pi^2 included in integrator

def integrate(poly):
    value=0
    for (a,b,c),coef in sp.Poly(sp.expand(poly),s,t,u).terms():
        if b%2==0:
            k=a+b+c+3
            value += coef*sp.Rational(2,(b+1)*(b+c+2))*sp.factorial(k-1)/(2*z)**k
    return sp.pi**2*value

S=sp.zeros(10); H=sp.zeros(10)
D=[(sp.diff(p,s)-z*p,sp.diff(p,t),sp.diff(p,u)) for p in polys]
for i in range(10):
    for j in range(i,10):
        a,b,c=D[i]; d,e,f=D[j]
        kinetic=measure*(a*d+b*e+c*f)+s*(u*u-t*t)*(a*f+c*d)+t*(s*s-u*u)*(b*f+c*e)
        potential=(-8*s*u+s*s-t*t)*polys[i]*polys[j]
        S[i,j]=S[j,i]=integrate(measure*polys[i]*polys[j])
        H[i,j]=H[j,i]=integrate(kinetic+potential)
Sf=sp.lambdify(z,S,'numpy'); Hf=sp.lambdify(z,H,'numpy')
models=[]
for n,label in [(1,'Product'),(2,'2 functions'),(10,'10 functions')]:
    def state(zz): return eigh(Hf(zz)[:n,:n],Sf(zz)[:n,:n])
    opt=minimize_scalar(lambda zz:state(zz)[0][0],bounds=(1,3),method='bounded',options={'xatol':1e-12})
    energies,vec=state(opt.x)
    models.append(dict(n=n,label=label,zeta=opt.x,energy=energies[0],c=vec[:,0]))
assert abs(models[-1]['energy']+2.903602728537)<1e-10

def polynomial(R,r,mu,m):
    ss=R+r; tt=R-r; uu=np.sqrt(np.maximum(0,R*R+r*r-2*R*r*mu))
    terms=[np.ones_like(uu),uu,tt*tt,ss,ss*ss,uu*uu,uu*ss,tt*tt*uu,uu**3,tt*tt*uu*uu]
    return sum(c*v for c,v in zip(m['c'],terms))

def denominator(R,m,order=100):
    yy,ww=roots_laguerre(order); mu,vv=roots_legendre(order)
    r=yy[:,None]/(2*m['zeta'])
    p=polynomial(R,r,mu[None,:],m)
    return 2*np.pi*np.sum(ww[:,None]*vv[None,:]*r*r*p*p)/(2*m['zeta'])

def conditional(R,x,y,m):
    r=np.hypot(x,y); mu=np.divide(x,r,out=np.zeros_like(r),where=r>0)
    return np.exp(-2*m['zeta']*r)*polynomial(R,r,mu,m)**2/denominator(R,m)

Rs=[0.5,1.0,2.0]
grid=np.linspace(-3,3,401); X,Y=np.meshgrid(grid,grid)
plt.rcParams.update({'font.size':11,'axes.titlesize':12,'figure.dpi':150})
fig,axs=plt.subplots(3,3,figsize=(11,10),sharex=True,sharey=True,layout='constrained')
for i,R in enumerate(Rs):
    for j,m in enumerate(models):
        ax=axs[i,j]; q=conditional(R,X,Y,m)
        im=ax.pcolormesh(X,Y,q,norm=LogNorm(1e-5,2),cmap='viridis',rasterized=True,shading='auto')
        ax.plot(0,0,'+',color='white',ms=9,mew=1.5)
        ax.plot(R,0,'o',mfc='none',mec='#ff6b6b',ms=7,mew=1.5)
        ax.set_aspect('equal'); ax.set_title(f"{m['label']}  |  R = {R:g} a₀")
        if i==2:ax.set_xlabel('x₂ / a₀')
        if j==0:ax.set_ylabel('y₂ / a₀')
fig.colorbar(im,ax=axs,label='Conditional volume density / a₀⁻³ (log scale)',shrink=.8)
fig.suptitle('Helium: where is electron 2 when electron 1 is at (R, 0, 0)?\nPlane z₂ = 0; white +: nucleus; red circle: fixed electron 1',fontsize=14)
fig.savefig(OUT/'conditional_density_comparison.png');plt.close(fig)

# Correlation-only difference against the SAME wavefunction's marginal density.
m=models[-1]
rgrid=np.linspace(0,np.sqrt(18),701)
marg=np.array([np.exp(-2*m['zeta']*r)*denominator(r,m) for r in rgrid])
baseline=np.interp(np.hypot(X,Y),rgrid,marg)
diffs=[conditional(R,X,Y,m)-baseline for R in Rs]
limit=max(np.max(np.abs(d)) for d in diffs)
fig,axs=plt.subplots(1,3,figsize=(12,4.6),sharey=True,layout='constrained')
for ax,R,d in zip(axs,Rs,diffs):
    im=ax.pcolormesh(X,Y,d,cmap='RdBu_r',norm=TwoSlopeNorm(0,-limit,limit),shading='auto',rasterized=True)
    ax.plot(0,0,'+',color='black',ms=9); ax.plot(R,0,'o',mfc='none',mec='black',ms=7)
    ax.set(aspect='equal',title=f'R = {R:g} a₀',xlabel='x₂ / a₀')
axs[0].set_ylabel('y₂ / a₀')
fig.colorbar(im,ax=axs,label='Density change / a₀⁻³',shrink=.8)
fig.suptitle('10 functions: conditional density − its own marginal density\nRed: enhanced; blue: depleted. Each full 3D difference integrates to zero.',fontsize=13)
fig.savefig(OUT/'conditional_correlation_difference.png');plt.close(fig)

fig,axs=plt.subplots(1,3,figsize=(12,4.4),sharey=True,layout='constrained')
xx=np.linspace(-2.5,2.5,1001)
for ax,R in zip(axs,Rs):
    for m,col,ls in zip(models,['#555555','#0072B2','#D55E00'],['--','-.','-']):
        ax.plot(xx,conditional(R,xx,np.zeros_like(xx),m),color=col,ls=ls,label=m['label'],lw=2)
    ax.axvline(R,color='gray',ls=':',lw=1); ax.axvline(0,color='gray',lw=.6)
    ax.set(title=f'R = {R:g} a₀',xlabel='x₂ / a₀',xlim=(-2.5,2.5))
    ax.spines[['top','right']].set_visible(False)
axs[0].set_ylabel('Conditional volume density / a₀⁻³');axs[-1].legend(frameon=False)
fig.suptitle('Cuts along the nucleus–electron axis (y₂ = z₂ = 0)\nThese are cuts of a 3D density, not normalized 1D probability densities.',fontsize=13)
fig.savefig(OUT/'conditional_density_axis_cuts.png');plt.close(fig)

checks=[]
for m in models:
    for R in Rs:
        d=denominator(R,m,100);fine=denominator(R,m,160)
        checks.append({'model':m['label'],'R':R,'relative_normalization_change':abs(fine/d-1)})
assert max(x['relative_normalization_change'] for x in checks)<2e-5
result={'models':[{**m,'c':m['c'].tolist()} for m in models], 'normalization_checks':checks,
        'note':'3D-normalized conditional densities; planar slices are not renormalized. Product is optimized single-exponential product, not numerical Hartree-Fock.'}
(OUT/'results.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
