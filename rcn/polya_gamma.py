"""Collapsed Pólya–Gamma Gibbs updates for the original logistic mixed model.

Log-SD updates integrate the Gaussian coefficients conditional on augmentation;
coefficients are redrawn immediately afterward (partially collapsed Gibbs order).
"""
import math
import numpy as np
from scipy.linalg import cho_factor,cho_solve,solve_triangular


def gaussian_system(gram,b,logs,ident,k,fe):
    precision=np.r_[np.full(k,fe**-2),np.exp(-2*logs[ident])]
    matrix=gram+np.diag(precision)
    factor=cho_factor(matrix,lower=True,check_finite=False)
    mean=cho_solve(factor,b,check_finite=False)
    return factor,mean


def collapsed_log_sd_density(logs,gram,b,ident,k,fe):
    if np.any(abs(logs)>300):return -np.inf
    factor,mean=gaussian_system(gram,b,logs,ident,k,fe)
    return float(-np.sum(logs[ident])-np.log(np.diag(factor[0])).sum()+.5*b@mean-.5*logs@logs)


def slice_update(value,log_density,rng,width=.8):
    level=log_density(value)-rng.exponential()
    left=value-width*rng.random();right=left+width
    while log_density(left)>level:left-=width
    while log_density(right)>level:right+=width
    for _ in range(10000):
        proposal=rng.uniform(left,right)
        if log_density(proposal)>=level:return proposal
        if proposal<value:left=proposal
        else:right=proposal
    raise RuntimeError('Slice sampler failed to contract; retain failed attempt')


def step(w,n,y,ident,k,fe,theta,logs,rng):
    from polyagamma import random_polyagamma
    omega=random_polyagamma(n,w@theta,method='devroye',random_state=rng)
    gram=w.T@(omega[:,None]*w);b=w.T@(y-n/2)
    for j in range(2):
        def density(value):
            candidate=logs.copy();candidate[j]=value
            return collapsed_log_sd_density(candidate,gram,b,ident,k,fe)
        logs[j]=slice_update(logs[j],density,rng)
    factor,mean=gaussian_system(gram,b,logs,ident,k,fe)
    theta=mean+solve_triangular(factor[0].T,rng.normal(size=len(mean)),lower=False,check_finite=False)
    return theta,logs
