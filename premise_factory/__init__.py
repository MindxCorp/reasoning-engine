# premise_factory/__init__.py
"""
Premise Factory: Multi-layer context-preserving text extraction, logical premise
simplification, and Irving Copi Symbolic Logic AST / 19-Rule / Truth Table engine.
"""

from premise_factory.text_extractor import (
    extract_from_text,
    extract_from_file,
    extract_from_url,
)
from premise_factory.copi_engine import (
    parse_formula,
    format_copi,
    format_ast,
    format_ascii,
    build_truth_table,
    derive_copi_proof,
    apply_replacement_rules,
    apply_inference_rules,
    get_copi_reference_catalog,
)
from premise_factory.pipeline import analyze_document

__all__ = [
    "extract_from_text",
    "extract_from_file",
    "extract_from_url",
    "parse_formula",
    "format_copi",
    "format_ast",
    "format_ascii",
    "build_truth_table",
    "derive_copi_proof",
    "apply_replacement_rules",
    "apply_inference_rules",
    "get_copi_reference_catalog",
    "analyze_document",
]
