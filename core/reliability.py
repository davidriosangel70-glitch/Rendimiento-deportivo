import numpy as np
from scipy.stats import ttest_rel, t

def reliability(first,second):
    a,b=np.asarray(first,dtype=float),np.asarray(second,dtype=float)
    if a.ndim!=1 or a.shape!=b.shape or len(a)<3 or not np.isfinite([a,b]).all():
        raise ValueError("Se requieren al menos tres pares completos")
    x=np.column_stack([a,b])
    n,k=x.shape
    grand=x.mean()
    msr=k*np.sum((x.mean(axis=1)-grand)**2)/(n-1)
    msc=n*np.sum((x.mean(axis=0)-grand)**2)/(k-1)
    mse=np.sum((x-x.mean(axis=1)[:,None]-x.mean(axis=0)+grand)**2)/((n-1)*(k-1))
    denominator=msr+(k-1)*mse+k*(msc-mse)/n
    d=b-a
    sd=d.std(ddof=1)
    te=sd/np.sqrt(2)
    margin=t.ppf(.975,n-1)*sd/np.sqrt(n)
    p=float(ttest_rel(b,a).pvalue) if sd>0 else None
    return dict(n=n,bias=float(d.mean()),typical_error=float(te),mdc95=float(1.96*np.sqrt(2)*te),icc=float((msr-mse)/denominator) if denominator>0 else None,p=p,ci_low=float(d.mean()-margin),ci_high=float(d.mean()+margin),loa_low=float(d.mean()-1.96*sd),loa_high=float(d.mean()+1.96*sd))
