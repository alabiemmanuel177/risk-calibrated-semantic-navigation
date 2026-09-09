"""Generic added-cost control, using only the same live ensemble outputs."""
import numpy as np


def generic_uncertainty(uncertainty,scale):
    if scale<=0:raise ValueError('Positive frozen scale required')
    normalized=np.clip(np.asarray(uncertainty)/scale,0.,1.)
    return np.full_like(uncertainty,normalized.mean()*scale)


def main():
    import sys
    from pathlib import Path
    root=Path(__file__).resolve().parents[1]
    sys.path[:0]=[str(root),str(root/'src/semantic_perception')]
    from semantic_perception import live_risk_node as live
    original=live.pixel_risk
    def generic(probabilities,weights,uncertainty,lambda_u,uncertainty_scale):
        return original(probabilities,weights,generic_uncertainty(uncertainty,uncertainty_scale),lambda_u,uncertainty_scale)
    live.pixel_risk=generic
    live.main()
if __name__=='__main__':main()
