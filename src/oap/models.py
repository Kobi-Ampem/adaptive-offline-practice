"""Every model the evaluation runner can cross-validate, by name."""

from .bkt import BKT
from .evaluate import GlobalRate, SkillRate
from .pfa import PFA


def _dkt(**kw):
    from .dkt import DKT  # PyTorch is only imported when DKT is used

    return DKT(**kw)


MODELS = {"global": GlobalRate, "skill": SkillRate, "bkt": BKT, "pfa": PFA, "dkt": _dkt}
