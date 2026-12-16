import json
from datetime import date
from src.tier_compliance import VendorDossier, evaluate_tier_compliance, export_stage1_handoff


def test_tier_1_sabic_full_compliance_passes():
    dossier = VendorDossier(
        client_name="SABIC Agri-Nutrients",
        tier=1,
        iso_certifications=["ISO 9001", "ISO 14001", "ISO 45001"],
        aramco_vendor_id="10121275",
        sabic_ariba_registered=True,
        sabic_code_of_conduct_signed=True,
        group_ccc_valid=True,
        trir=0.20,
    )
    result = evaluate_tier_compliance(dossier)
    assert result["status"] == "PASS"
    assert result["passed"] is True
    assert result["priority_account"] == "PRIORITY_1_SABIC"
    assert result["failures"] == []


def test_tier_1_sabic_rejects_missing_ccc_and_ariba():
    dossier = VendorDossier(
        client_name="SABIC Petrokemya",
        tier=1,
        iso_certifications=["ISO 9001", "ISO 14001", "ISO 45001"],
        aramco_vendor_id="10121275",
        sabic_ariba_registered=False,
        sabic_code_of_conduct_signed=False,
        group_ccc_valid=False,
        trir=0.20,
    )
    result = evaluate_tier_compliance(dossier)
    assert result["status"] == "REJECTED"
    assert any("Ariba" in msg for msg in result["failures"])
    assert any("CCC" in msg for msg in result["failures"])


def test_tier_2_turnaround_contractor_passes_without_ccc():
    dossier = VendorDossier(
        client_name="Jubail Turnaround Mechanical EPC",
        tier=2,
        iso_certifications=["ISO 9001", "ISO 45001"],
        trir=0.65,
    )
    result = evaluate_tier_compliance(dossier)
    assert result["status"] == "PASS"
    assert result["failures"] == []


def test_tier_3_rejects_missing_lifting_and_rigger_cards():
    dossier = VendorDossier(
        client_name="Local Site Logistics Vendor",
        tier=3,
        iso_certifications=["ISO 9001"],
        trir=0.40,
        aramco_rigger_operator_cards_valid=False,
        third_party_lifting_certs_valid=False,
    )
    result = evaluate_tier_compliance(dossier)
    assert result["status"] == "REJECTED"
    assert len(result["failures"]) == 2


def test_expired_cr_and_group_ccc_rejected():
    dossier = VendorDossier(
        client_name="SABIC Sharq",
        tier=1,
        reference_date=date(2026, 12, 16),
        cr_expiry=date(2026, 11, 30),
        iso_certifications=["ISO 9001", "ISO 14001", "ISO 45001"],
        aramco_vendor_id="10121275",
        sabic_ariba_registered=True,
        sabic_code_of_conduct_signed=True,
        group_ccc_valid=True,
        group_ccc_expiry=date(2026, 12, 1),
        trir=0.15,
    )
    result = evaluate_tier_compliance(dossier)
    assert result["status"] == "REJECTED"
    assert any("Commercial Registration (CR) expired" in msg for msg in result["failures"])
    assert any("Group Cybersecurity Compliance Certificate (CCC) expired" in msg for msg in result["failures"])


def test_expiring_soon_certificate_triggers_warning_but_passes():
    dossier = VendorDossier(
        client_name="SABIC Ibn Zahr",
        tier=1,
        reference_date=date(2026, 12, 16),
        gosi_expiry=date(2027, 1, 5),
        iso_certifications=["ISO 9001", "ISO 14001", "ISO 45001"],
        aramco_vendor_id="10121275",
        sabic_ariba_registered=True,
        sabic_code_of_conduct_signed=True,
        group_ccc_valid=True,
        trir=0.15,
    )
    result = evaluate_tier_compliance(dossier)
    assert result["status"] == "PASS"
    assert any("GOSI certificate expires in 20 days" in msg for msg in result["warnings"])


def test_export_stage1_handoff_json(tmp_path):
    dossier = VendorDossier(
        client_name="SABIC",
        tier=1,
        iso_certifications=["ISO 9001", "ISO 14001", "ISO 45001"],
        aramco_vendor_id="10121275",
        sabic_ariba_registered=True,
        sabic_code_of_conduct_signed=True,
        group_ccc_valid=True,
    )
    result = evaluate_tier_compliance(dossier)
    out_file = export_stage1_handoff(result, tmp_path / "stage1_prequal_output.json")
    loaded = json.loads(out_file.read_text(encoding="utf-8"))
    assert loaded["stage"] == "STAGE_1_PREQUAL"
    assert loaded["priority_account"] == "PRIORITY_1_SABIC"
    assert loaded["passed"] is True
