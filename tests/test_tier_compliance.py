from src.tier_compliance import VendorDossier, evaluate_tier_compliance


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
