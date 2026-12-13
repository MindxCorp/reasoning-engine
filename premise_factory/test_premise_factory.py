# premise_factory/test_premise_factory.py
"""Comprehensive unit & FastAPI integration tests for Premise Factory."""

import io
import sys
import zipfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from fastapi.testclient import TestClient

from premise_factory.text_extractor import extract_from_text, extract_from_file
from premise_factory.copi_engine import (
    parse_formula,
    apply_inference_rules,
    apply_replacement_rules,
    build_truth_table,
    derive_copi_proof,
    get_copi_reference_catalog,
)
from premise_factory.pipeline import analyze_document
from web.server import app


def test_copi_symbols_and_ast():
    cases = [
        ("(NOT p)", "~p"),
        ("(AND p q)", "p • q"),
        ("(OR p q)", "p ∨ q"),
        ("(IMP p q)", "p ⊃ q"),
        ("(IFF p q)", "p ≡ q"),
        ("(FORALL x (P x))", "(x)Px"),
        ("(EXISTS x (P x))", "(∃x)Px"),
        ("(FORALL x (IMP (H x) (M x)))", "(x)(Hx ⊃ Mx)"),
    ]
    for ast_str, expected_copi in cases:
        f = parse_formula(ast_str)
        assert f.to_ast() == ast_str, f"AST mismatch: {f.to_ast()} != {ast_str}"
        assert f.to_copi() == expected_copi, f"Copi mismatch: {f.to_copi()} != {expected_copi}"
        # Round-trip from Copi back to AST
        f2 = parse_formula(expected_copi)
        assert f2.to_ast() == ast_str, f"Round-trip failed for {expected_copi}: {f2.to_ast()} != {ast_str}"


def test_all_19_copi_rules():
    # Part A: Rules of Inference
    # 1. MP
    res = apply_inference_rules(["(IMP P Q)", "P"])
    assert any(r["rule"] == "MP" and r["ast"] == "Q" for r in res)

    # 2. MT
    res = apply_inference_rules(["(IMP P Q)", "(NOT Q)"])
    assert any(r["rule"] == "MT" and r["ast"] == "(NOT P)" for r in res)

    # 3. HS
    res = apply_inference_rules(["(IMP P Q)", "(IMP Q R)"])
    assert any(r["rule"] == "HS" and r["ast"] == "(IMP P R)" for r in res)

    # 4. DS
    res = apply_inference_rules(["(OR P Q)", "(NOT P)"])
    assert any(r["rule"] == "DS" and r["ast"] == "Q" for r in res)

    # 5. CD
    res = apply_inference_rules(["(AND (IMP P Q) (IMP R S))", "(OR P R)"])
    assert any(r["rule"] == "CD" and r["ast"] == "(OR Q S)" for r in res)

    # 6a. DD
    res = apply_inference_rules(["(AND (IMP P Q) (IMP R S))", "(OR (NOT Q) (NOT S))"])
    assert any(r["rule"] == "DD" and r["ast"] == "(OR (NOT P) (NOT R))" for r in res)

    # 6b. Abs
    res = apply_inference_rules(["(IMP P Q)"], include_abs=True)
    assert any(r["rule"] == "Abs" and r["ast"] == "(IMP P (AND P Q))" for r in res)

    # 7. Simp
    res = apply_inference_rules(["(AND P Q)"])
    assert any(r["rule"] == "Simp" and r["ast"] == "P" for r in res)

    # 8. Conj
    res = apply_inference_rules(["P", "Q"], goal="(AND P Q)")
    assert any(r["rule"] == "Conj" and r["ast"] == "(AND P Q)" for r in res)

    # 9. Add (constrained to target goal sub-formulas)
    res = apply_inference_rules(["P"], goal="(OR P Q)")
    assert any(r["rule"] == "Add" and r["ast"] == "(OR P Q)" for r in res)

    # Part B: Rules of Replacement (including sub-tree rewriting!)
    assert any(r["ast"] == "(OR (NOT P) (NOT Q))" for r in apply_replacement_rules("(NOT (AND P Q))", "DeM"))
    assert any(r["ast"] == "(AND (NOT P) (NOT Q))" for r in apply_replacement_rules("(NOT (OR P Q))", "DeM"))
    assert any(r["ast"] == "(OR Q P)" for r in apply_replacement_rules("(OR P Q)", "Com"))
    assert any(r["ast"] == "(AND Q P)" for r in apply_replacement_rules("(AND P Q)", "Com"))
    assert any(r["ast"] == "(OR (OR P Q) R)" for r in apply_replacement_rules("(OR P (OR Q R))", "Assoc"))
    assert any(r["ast"] == "(OR (AND P Q) (AND P R))" for r in apply_replacement_rules("(AND P (OR Q R))", "Dist"))
    assert any(r["ast"] == "(AND (OR P Q) (OR P R))" for r in apply_replacement_rules("(OR P (AND Q R))", "Dist"))
    assert any(r["ast"] == "P" for r in apply_replacement_rules("(NOT (NOT P))", "DN"))
    assert any(r["ast"] == "(IMP (NOT Q) (NOT P))" for r in apply_replacement_rules("(IMP P Q)", "Trans"))
    assert any(r["ast"] == "(OR (NOT P) Q)" for r in apply_replacement_rules("(IMP P Q)", "Impl"))
    assert any(r["ast"] == "(AND (IMP P Q) (IMP Q P))" for r in apply_replacement_rules("(IFF P Q)", "Equiv"))
    assert any(r["ast"] == "(OR (AND P Q) (AND (NOT P) (NOT Q)))" for r in apply_replacement_rules("(IFF P Q)", "Equiv"))
    assert any(r["ast"] == "(IMP P (IMP Q R))" for r in apply_replacement_rules("(IMP (AND P Q) R)", "Exp"))
    assert any(r["ast"] == "P" for r in apply_replacement_rules("(OR P P)", "Taut"))
    # Sub-tree rewrite check: DeM inside an implication antecedent
    sub_res = apply_replacement_rules("(IMP (NOT (AND P Q)) R)", "DeM")
    assert any(r["ast"] == "(IMP (OR (NOT P) (NOT Q)) R)" for r in sub_res)


def test_socrates_example_exact():
    text = """As far as we know, every human is mortal.
We know that Socrates is a human.
And so, Socrates is definitely mortal."""
    ext = extract_from_text(text)
    result = analyze_document(ext, extraction_mode="deterministic")

    expected_premises = "All humans are mortals.\nSocrates is human.\nTherefore, Socrates is mortal."
    assert result["premises_text"] == expected_premises, f"Got:\n{result['premises_text']}"

    arg = result["arguments"][0]
    assert arg["truth_table"]["valid"] is True
    assert arg["truth_table"]["verdict"] == "VALID"
    assert arg["truth_table"]["total_rows"] == 4
    assert arg["truth_table"]["critical_row_count"] == 1
    assert arg["proof"]["proved"] is True
    rules_used = [s["rule"] for s in arg["proof"]["steps"]]
    assert "UI" in rules_used and "MP" in rules_used


def test_multi_argument_chained_and_consistency():
    text = """# Stage 1
If the primary database loses quorum, then the cluster enters read-only mode.
In fact, the primary database loses quorum.
Therefore, the cluster enters read-only mode.

# Stage 2
If the cluster enters read-only mode, then the failover coordinator promotes the replica.
Consequently, the failover coordinator promotes the replica."""
    ext = extract_from_text(text)
    result = analyze_document(ext, extraction_mode="deterministic")

    assert len(result["arguments"]) == 2
    # Consistent symbol for "cluster enters read-only mode" across both arguments
    arg1_conc_ast = result["arguments"][0]["conclusion"]["ast"]
    arg2_prem_asts = [p["ast"] for p in result["arguments"][1]["premises"]]
    assert arg1_conc_ast in arg2_prem_asts
    assert 1 in result["arguments"][1]["chained_from_arguments"]
    assert result["arguments"][1]["is_final_conclusion"] is True
    assert result["chained_summary"] is not None
    assert result["chained_summary"]["truth_table"]["valid"] is True


def test_invalid_fallacy_counterexample():
    text = """If it rains heavily, then the street gets wet.
The street gets wet.
Therefore, it rains heavily."""
    ext = extract_from_text(text)
    result = analyze_document(ext, extraction_mode="deterministic")
    tt = result["arguments"][0]["truth_table"]
    assert tt["valid"] is False
    assert tt["verdict"] == "INVALID"
    assert len(tt["counterexamples"]) == 1


def test_file_extractors():
    # HTML
    html_bytes = b"<html><head><title>Logic Note</title></head><body><nav>Menu</nav><main><h1>Argument</h1><p>Every human is mortal. Socrates is a human. Therefore, Socrates is mortal.</p></main></body></html>"
    ext_html = extract_from_file("test.html", html_bytes)
    assert "Menu" not in ext_html.full_text
    assert "Socrates" in ext_html.full_text

    # DOCX (minimal in-memory OOXML)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr(
            "word/document.xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '<w:body><w:p><w:r><w:t>Every human is mortal.</w:t></w:r></w:p>'
            '<w:p><w:r><w:t>Socrates is a human.</w:t></w:r></w:p>'
            '<w:p><w:r><w:t>Therefore, Socrates is mortal.</w:t></w:r></w:p></w:body></w:document>',
        )
    ext_docx = extract_from_file("test.docx", buf.getvalue())
    assert "Socrates is a human." in ext_docx.full_text


def test_fastapi_endpoints():
    client = TestClient(app)

    r_page = client.get("/premise-factory")
    assert r_page.status_code == 200
    assert "no-store" in r_page.headers.get("cache-control", "")
    assert "Premise Factory" in r_page.text
    assert "resetPremiseFactory()" in r_page.text

    r_css = client.get("/premise-factory/premise_factory.css")
    assert r_css.status_code == 200
    assert "no-store" in r_css.headers.get("cache-control", "")

    r_js = client.get("/premise-factory/premise_factory.js")
    assert r_js.status_code == 200
    assert "no-store" in r_js.headers.get("cache-control", "")
    assert "premise_factory_state_v1" in r_js.text

    r_chat = client.get("/chat")
    assert r_chat.status_code == 200
    assert "no-store" in r_chat.headers.get("cache-control", "")
    assert r_chat.text.count("/premise-factory") >= 2
    assert "Go to Premise Factory" in r_chat.text
    assert "cognitive_chat_state_v1" in r_chat.text
    assert "resetChat()" in r_chat.text

    # Server-backed UI state round-trip (chat + premise_factory + handoff)
    for key in ("chat", "premise_factory", "chat_handoff"):
        r_save = client.post(f"/api/ui-state/{key}", json={"sample": key, "savedAt": 12345})
        assert r_save.status_code == 200
        r_get = client.get(f"/api/ui-state/{key}")
        assert r_get.status_code == 200
        assert r_get.json()["state"]["sample"] == key
        r_del = client.delete(f"/api/ui-state/{key}")
        assert r_del.status_code == 200
        r_after = client.get(f"/api/ui-state/{key}")
        assert r_after.json()["state"] is None

    r_rules = client.get("/api/premise-factory/rules")
    assert r_rules.status_code == 200
    rules_data = r_rules.json()
    assert len(rules_data["symbols"]) == 7
    assert len(rules_data["rules_of_inference"]) == 10  # 1-9 including 6 DD & 6b Abs
    assert len(rules_data["rules_of_replacement"]) == 10  # 10-19

    r_analyze = client.post(
        "/api/premise-factory/analyze",
        json={
            "text": "As far as we know, every human is mortal.\nWe know that Socrates is a human.\nAnd so, Socrates is definitely mortal.",
            "extraction_mode": "deterministic",
        },
    )
    assert r_analyze.status_code == 200
    data = r_analyze.json()
    assert data["status"] == "success"
    assert "All humans are mortals." in data["premises_text"]
    assert "(FORALL x (IMP (H x) (M x)))" in data["symbolic_output"]["ast"]

    r_file = client.post(
        "/api/premise-factory/analyze-file",
        files={"file": ("socrates.txt", b"Every human is mortal.\nSocrates is a human.\nTherefore, Socrates is mortal.", "text/plain")},
        data={"extraction_mode": "deterministic"},
    )
    assert r_file.status_code == 200
    assert r_file.json()["arguments"][0]["truth_table"]["verdict"] == "VALID"

    r_eval = client.post(
        "/api/premise-factory/evaluate-symbolic",
        json={"premises": ["(IMP P Q)", "(NOT Q)", "(OR P R)"], "conclusion": "R"},
    )
    assert r_eval.status_code == 200
    ev = r_eval.json()
    assert ev["truth_table"]["verdict"] == "VALID"
    assert ev["proof"]["proved"] is True

    r_rule = client.post(
        "/api/premise-factory/apply-rule",
        json={"mode": "replacement", "formula": "(NOT (AND P Q))", "rule_code": "DeM"},
    )
    assert r_rule.status_code == 200
    assert r_rule.json()["results"][0]["ast"] == "(OR (NOT P) (NOT Q))"


def test_copi_rules_preset_and_chained_preset():
    # Copi 19-Rule preset (MT + DS)
    copi_txt = """Premise 1: If the encryption key is rotated, then the session token expires.
Premise 2: The session token does not expire.
Premise 3: Either the encryption key is rotated or the audit alarm triggers.
Therefore, the audit alarm triggers."""
    res = analyze_document(extract_from_text(copi_txt), extraction_mode="deterministic")
    arg = res["arguments"][0]
    assert arg["truth_table"]["verdict"] == "VALID", f"Expected VALID, got {arg['truth_table']}"
    assert arg["proof"]["proved"] is True, f"Expected proof, got {arg['proof']}"
    rules = [s["rule"] for s in arg["proof"]["steps"]]
    assert "MT" in rules and "DS" in rules, f"Expected MT & DS in proof steps: {rules}"

    # Multi-argument chained preset (3 chained stages)
    chained_txt = """# System Failover Audit
If the primary database loses quorum, then the cluster enters read-only mode.
In fact, the primary database loses quorum.
Therefore, the cluster enters read-only mode.

# Escalation Policy
If the cluster enters read-only mode, then the failover coordinator promotes the replica.
If the failover coordinator promotes the replica, then client writes resume safely.
Consequently, the failover coordinator promotes the replica.
In conclusion, client writes resume safely."""
    res2 = analyze_document(extract_from_text(chained_txt), extraction_mode="deterministic")
    print("\n--- Chained Preset Premises ---")
    print(res2["premises_text"])
    print("\n--- Chained Preset Symbolic ---")
    print(res2["symbolic_output"]["combined"])
    assert res2["chained_summary"] is not None
    assert res2["chained_summary"]["truth_table"]["verdict"] == "VALID"
    assert res2["chained_summary"]["proof"]["proved"] is True


if __name__ == "__main__":
    test_copi_symbols_and_ast()
    print("[PASS] Copi symbols & AST round-trip")
    test_all_19_copi_rules()
    print("[PASS] All 19 Copi Rules (Part A Inference + Part B Replacement)")
    test_socrates_example_exact()
    print("[PASS] Socrates syllogism exact simplification, AST, truth table & proof")
    test_multi_argument_chained_and_consistency()
    print("[PASS] Multi-argument chained conclusions & document-wide symbol consistency")
    test_invalid_fallacy_counterexample()
    print("[PASS] Invalid fallacy counterexample detection")
    test_file_extractors()
    print("[PASS] Context-preserving HTML & DOCX file extraction")
    test_fastapi_endpoints()
    print("[PASS] FastAPI routes & API endpoints")
    test_copi_rules_preset_and_chained_preset()
    print("[PASS] Copi 19-Rule preset (MT + DS) & 3-stage chained document preset")
    print("\nALL PREMISE FACTORY TESTS PASSED!")
