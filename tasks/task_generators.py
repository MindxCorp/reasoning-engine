# agents/task_generators.py

from tasks.deduction import generate_deduction_task
from tasks.abduction import generate_abduction_task
from tasks.induction import generate_induction_task
from tasks.counterfactual import generate_counterfactual_task
from tasks.teleological import generate_teleological_task
from tasks.analogical import generate_analogical_task
from tasks.fuzzy_deduction import generate_fuzzy_deduction_task
from tasks.causal_induction import generate_causal_induction_task
from tasks.contrastive import generate_contrastive_task
from tasks.philosophical import generate_philosophical_deduction_task
from tasks.hybrid.teleo_abduction import generate_teleo_abduction_task

__all__ = [
    "generate_deduction_task",
    "generate_abduction_task",
    "generate_induction_task",
    "generate_counterfactual_task",
    "generate_teleological_task",
    "generate_analogical_task",
    "generate_fuzzy_deduction_task",
    "generate_causal_induction_task",
    "generate_contrastive_task",
    "generate_philosophical_deduction_task",
    "generate_teleo_abduction_task"


]
