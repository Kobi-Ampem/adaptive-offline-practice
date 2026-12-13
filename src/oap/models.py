"""Every model the evaluation runner can cross-validate, by name."""

from .bkt import BKT
from .evaluate import GlobalRate, SkillRate

MODELS = {"global": GlobalRate, "skill": SkillRate, "bkt": BKT}
