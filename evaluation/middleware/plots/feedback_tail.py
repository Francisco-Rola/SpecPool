"""Feedback timing models shared by the native campaign plots."""

import numpy as np


# All times are elapsed nanoseconds. Legacy next-window accounting is projected;
# between_blocks uses the measured duration of feedback after canonical commit.
def tail_models(P,R,F,C,pre_build=None,after_commit=None):
    P,R,F=np.asarray(P,float),np.asarray(R,float),np.asarray(F,float)
    C=np.asarray(C,float)
    if np.any(F<0): raise ValueError('Negative feedback')
    if pre_build is None:
        # Legacy archive has no split; placing all feedback after reconciliation is a conservative bound.
        pre_build=np.zeros_like(F)
    pre_build=np.asarray(pre_build,float)
    if np.any(pre_build<0) or np.any(pre_build>F): raise ValueError('Invalid feedback split')
    prior=np.r_[0.,F[:-1]]  # one feedback update per preceding block; reset for every independent sample
    base=R+np.maximum(0,P-C)
    models={'sync':R+F-pre_build+np.maximum(0,P-(C-pre_build)),
            'conservative':base+F,
            'offpath':base,
            'next_budget':R+np.maximum(0,P-(C-prior))}
    if after_commit is not None:
        after_commit=np.asarray(after_commit,float)
        if after_commit.shape!=F.shape or np.any(~np.isfinite(after_commit)) or np.any(after_commit<F):
            raise ValueError('Invalid between-block feedback duration')
        # No measured independent candidate-selection time in this evaluator.
        # Charge the entire previous update against the next window, not P.
        models['between_blocks']=R+np.maximum(0,P-(C-np.r_[0.,after_commit[:-1]]))
    return models
