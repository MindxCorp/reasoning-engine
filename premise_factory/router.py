# premise_factory/router.py
"""
FastAPI Router for the Premise Factory page and Symbolic Logic API endpoints.
Mounted by `web/server.py` alongside Mission Control (`/`) and Cognitive Chat (`/chat`).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Body, File, Form, UploadFile
from fastapi.responses import FileResponse, JSONResponse

from premise_factory.text_extractor import (
    extract_from_file,
    extract_from_text,
    extract_from_url,
)
from premise_factory.copi_engine import (
    apply_inference_rules,
    apply_replacement_rules,
    build_truth_table,
    derive_copi_proof,
    get_copi_reference_catalog,
    parse_formula,
)
from premise_factory.pipeline import analyze_document

PREMISE_FACTORY_DIR = Path(__file__).resolve().parent

router = APIRouter(tags=["Premise Factory"])


# =============================================================================
# UI Page & Asset Routes
# =============================================================================

@router.get("/premise-factory")
@router.get("/premise_factory")
def serve_premise_factory_page():
    return FileResponse(PREMISE_FACTORY_DIR / "index.html")


@router.get("/premise-factory/premise_factory.css")
def serve_premise_factory_css():
    return FileResponse(PREMISE_FACTORY_DIR / "premise_factory.css", media_type="text/css")


@router.get("/premise-factory/premise_factory.js")
def serve_premise_factory_js():
    return FileResponse(PREMISE_FACTORY_DIR / "premise_factory.js", media_type="application/javascript")


# =============================================================================
# API Endpoints
# =============================================================================

@router.get("/api/premise-factory/rules")
def get_rules_catalog():
    """Returns the complete Irving Copi symbol table & 19 Rules (Part A + Part B)."""
    return get_copi_reference_catalog()


@router.post("/api/premise-factory/analyze")
def analyze_text_or_url(payload: Dict[str, Any] = Body(...)):
    """
    Runs the 3-layer Premise Factory pipeline on raw text or a URL.
    Body:
      - text: optional raw prose/argument text
      - url: optional http(s) URL to fetch & extract
      - extraction_mode: "auto" | "deterministic" | "llm"
      - include_truth_table: bool (default True)
      - include_proof: bool (default True)
    """
    text = (payload.get("text") or "").strip()
    url = (payload.get("url") or "").strip()
    extraction_mode = str(payload.get("extraction_mode") or "auto")
    include_truth_table = bool(payload.get("include_truth_table", True))
    include_proof = bool(payload.get("include_proof", True))

    if not text and not url:
        return JSONResponse(
            status_code=400,
            content={"status": "error", "error": "Please supply input text, a URL, or upload a document file."},
        )

    try:
        if url:
            extraction = extract_from_url(url)
        else:
            extraction = extract_from_text(text, source_name="Direct Input")

        if not extraction.blocks:
            return JSONResponse(
                status_code=422,
                content={
                    "status": "error",
                    "error": "No readable text blocks could be extracted.",
                    "warnings": extraction.warnings,
                },
            )

        return analyze_document(
            extraction=extraction,
            extraction_mode=extraction_mode,
            include_truth_table=include_truth_table,
            include_proof=include_proof,
        )
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"status": "error", "error": f"Analysis failed: {str(e)}"},
        )


@router.post("/api/premise-factory/analyze-file")
async def analyze_uploaded_file(
    file: UploadFile = File(...),
    extraction_mode: str = Form("auto"),
    include_truth_table: bool = Form(True),
    include_proof: bool = Form(True),
):
    """
    Accepts an uploaded file (.pdf, .docx, .txt, .md, .html, .rtf, .json, .csv),
    extracts context-preserving blocks, and runs the 3-layer Premise Factory pipeline.
    """
    try:
        content = await file.read()
        if not content:
            return JSONResponse(
                status_code=400,
                content={"status": "error", "error": "Uploaded file is empty."},
            )
        if len(content) > 12 * 1024 * 1024:
            return JSONResponse(
                status_code=413,
                content={"status": "error", "error": "File exceeds 12 MB size limit."},
            )

        filename = file.filename or "uploaded_document.txt"
        extraction = extract_from_file(filename, content)

        if not extraction.blocks:
            return JSONResponse(
                status_code=422,
                content={
                    "status": "error",
                    "error": "No readable text could be extracted from the uploaded file.",
                    "warnings": extraction.warnings,
                    "extractor_used": extraction.extractor_used,
                },
            )

        return analyze_document(
            extraction=extraction,
            extraction_mode=extraction_mode,
            include_truth_table=include_truth_table,
            include_proof=include_proof,
        )
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"status": "error", "error": f"File analysis failed: {str(e)}"},
        )


@router.post("/api/premise-factory/evaluate-symbolic")
def evaluate_symbolic_argument(payload: Dict[str, Any] = Body(...)):
    """
    Parses user-edited Copi/AST symbolic formulas directly and computes:
    - Canonical Copi, AST, and Normalized ASCII representations
    - Irving Copi 2^n Truth Table validity test
    - 19-Rule Automated Forward-Chaining Copi Proof
    """
    premises_raw: List[str] = [str(p).strip() for p in (payload.get("premises") or []) if str(p).strip()]
    conclusion_raw: str = str(payload.get("conclusion") or "").strip()

    if not premises_raw or not conclusion_raw:
        return JSONResponse(
            status_code=400,
            content={"status": "error", "error": "Both premises and a conclusion are required."},
        )

    try:
        parsed_prems = [parse_formula(p) for p in premises_raw]
        parsed_conc = parse_formula(conclusion_raw)

        truth_table = build_truth_table(parsed_prems, parsed_conc)
        proof = derive_copi_proof(parsed_prems, parsed_conc)

        return {
            "status": "success",
            "premises": [
                {"copi": f.to_copi(), "ast": f.to_ast(), "ascii": f.to_ascii()}
                for f in parsed_prems
            ],
            "conclusion": {
                "copi": parsed_conc.to_copi(),
                "ast": parsed_conc.to_ast(),
                "ascii": parsed_conc.to_ascii(),
            },
            "truth_table": truth_table,
            "proof": proof,
        }
    except Exception as e:
        return JSONResponse(
            status_code=400,
            content={"status": "error", "error": f"Symbolic parse/evaluation error: {str(e)}"},
        )


@router.post("/api/premise-factory/apply-rule")
def apply_copi_rule(payload: Dict[str, Any] = Body(...)):
    """
    Interactive Copi 19-Rule Sandbox:
    - mode == "replacement": applies Part B bidirectional AST rewrites to `formula`
      (optionally filtered by `rule_code`: DeM, Com, Assoc, Dist, DN, Trans, Impl, Equiv, Exp, Taut).
    - mode == "inference": applies Part A top-level forward-chaining rules to `lines`
      (MP, MT, HS, DS, CD, DD, Abs, Simp, Conj, Add, UI).
    """
    mode = str(payload.get("mode") or "replacement").lower()
    try:
        if mode == "replacement":
            formula_str = str(payload.get("formula") or "").strip()
            rule_code: Optional[str] = payload.get("rule_code") or None
            if not formula_str:
                return JSONResponse(status_code=400, content={"status": "error", "error": "Formula is required."})
            f = parse_formula(formula_str)
            rewrites = apply_replacement_rules(f, rule_code=rule_code)
            return {
                "status": "success",
                "mode": "replacement",
                "input": {"copi": f.to_copi(), "ast": f.to_ast(), "ascii": f.to_ascii()},
                "results": rewrites,
            }
        elif mode == "inference":
            lines_raw = [str(x).strip() for x in (payload.get("lines") or []) if str(x).strip()]
            goal_raw = (payload.get("goal") or "").strip() or None
            include_abs = bool(payload.get("include_abs", True))
            if not lines_raw:
                return JSONResponse(status_code=400, content={"status": "error", "error": "At least one proof line is required."})
            parsed_lines = [parse_formula(x) for x in lines_raw]
            emitted = apply_inference_rules(parsed_lines, goal=goal_raw, include_conj=True, include_abs=include_abs)
            return {
                "status": "success",
                "mode": "inference",
                "lines": [{"line": i + 1, "copi": f.to_copi(), "ast": f.to_ast()} for i, f in enumerate(parsed_lines)],
                "results": [
                    {
                        "rule": r["rule"],
                        "citations": r["citations"],
                        "copi": r["copi"],
                        "ast": r["ast"],
                        "ascii": r["ascii"],
                    }
                    for r in emitted
                ],
            }
        else:
            return JSONResponse(status_code=400, content={"status": "error", "error": f"Unknown mode '{mode}'."})
    except Exception as e:
        return JSONResponse(
            status_code=400,
            content={"status": "error", "error": f"Rule application error: {str(e)}"},
        )
