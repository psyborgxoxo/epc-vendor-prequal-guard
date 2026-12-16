from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from typing import Literal
from pydantic import BaseModel, Field

TierLevel = Literal[1, 2, 3]


class VendorDossier(BaseModel):
    """Structured vendor readiness payload evaluated against Tier 1-3 gates."""

    company_name: str = "Lusail Vertex Company"
    client_name: str
    tier: TierLevel
    cr_valid: bool = True
    zatca_vat_valid: bool = True
    gosi_valid: bool = True
    chamber_of_commerce_valid: bool = True
    iso_certifications: list[str] = Field(default_factory=list)
    aramco_vendor_id: str | None = None
    sabic_ariba_registered: bool = False
    sabic_code_of_conduct_signed: bool = False
    group_ccc_valid: bool = False
    trir: float = 0.0
    aramco_rigger_operator_cards_valid: bool = False
    third_party_lifting_certs_valid: bool = False


@dataclass(frozen=True)
class TierPolicy:
    tier: TierLevel
    label: str
    required_isos: tuple[str, ...]
    max_trir: float
    require_aramco_vendor_id: bool = False
    require_sabic_onboarding: bool = False
    require_group_ccc: bool = False
    require_field_lifting_cards: bool = False


TIER_POLICIES: dict[TierLevel, TierPolicy] = {
    1: TierPolicy(
        tier=1,
        label="Tier 1 — Project Owners & Mega-LSTK (SABIC, Saudi Aramco, Samsung E&A)",
        required_isos=("ISO 9001", "ISO 14001", "ISO 45001"),
        max_trir=0.50,
        require_aramco_vendor_id=True,
        require_sabic_onboarding=True,
        require_group_ccc=True,
    ),
    2: TierPolicy(
        tier=2,
        label="Tier 2 — Mid-Tier EPC & Plant Turnaround Contractors",
        required_isos=("ISO 9001", "ISO 45001"),
        max_trir=0.80,
    ),
    3: TierPolicy(
        tier=3,
        label="Tier 3 — Local Crane, Rigging & Site Support Vendors",
        required_isos=("ISO 9001",),
        max_trir=1.00,
        require_field_lifting_cards=True,
    ),
}


def evaluate_tier_compliance(dossier: VendorDossier) -> dict:
    """Deterministically validate a vendor dossier against its target contracting tier."""
    policy = TIER_POLICIES[dossier.tier]
    failures: list[str] = []

    if not dossier.cr_valid:
        failures.append("Commercial Registration (CR) is missing or expired.")
    if not dossier.zatca_vat_valid:
        failures.append("ZATCA / VAT registration certificate is missing or expired.")
    if not dossier.gosi_valid:
        failures.append("GOSI social insurance certificate is missing or expired.")
    if not dossier.chamber_of_commerce_valid:
        failures.append("Chamber of Commerce membership is inactive.")

    normalized_isos = {iso.strip().upper() for iso in dossier.iso_certifications}
    for req_iso in policy.required_isos:
        if req_iso.upper() not in normalized_isos:
            failures.append(f"Missing mandatory certification: {req_iso}.")

    if dossier.trir > policy.max_trir:
        failures.append(
            f"TRIR {dossier.trir:.2f} exceeds Tier {policy.tier} limit of {policy.max_trir:.2f}."
        )

    if policy.require_aramco_vendor_id and not (dossier.aramco_vendor_id or "").strip():
        failures.append("Saudi Aramco Vendor ID is required for Tier 1 submissions.")

    if policy.require_sabic_onboarding and "SABIC" in dossier.client_name.upper():
        if not dossier.sabic_ariba_registered:
            failures.append("SABIC SAP Ariba SLP registration is incomplete.")
        if not dossier.sabic_code_of_conduct_signed:
            failures.append("SABIC Supplier Code of Conduct acknowledgement is missing.")

    if policy.require_group_ccc and not dossier.group_ccc_valid:
        failures.append("Group Cybersecurity Compliance Certificate (CCC) is missing or expired.")

    if policy.require_field_lifting_cards:
        if not dossier.aramco_rigger_operator_cards_valid:
            failures.append("Valid Aramco-certified rigger/operator cards are required for Tier 3.")
        if not dossier.third_party_lifting_certs_valid:
            failures.append("Third-party crane and lifting gear inspection certificates are missing.")

    status = "PASS" if not failures else "REJECTED"
    return {
        "company_name": dossier.company_name,
        "client_name": dossier.client_name,
        "tier": policy.tier,
        "tier_label": policy.label,
        "status": status,
        "passed": len(failures) == 0,
        "failures": failures,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate Tier 1-3 pre-qualification compliance.")
    parser.add_argument("--tier", type=int, choices=[1, 2, 3], required=True, help="Target contracting tier (1, 2, or 3)")
    parser.add_argument("--client", type=str, default="SABIC", help="Target client name")
    args = parser.parse_args()

    default_dossier = VendorDossier(
        client_name=args.client,
        tier=args.tier,  # type: ignore[arg-type]
        iso_certifications=["ISO 9001", "ISO 14001", "ISO 45001"],
        aramco_vendor_id="10121275",
        sabic_ariba_registered=True,
        sabic_code_of_conduct_signed=True,
        group_ccc_valid=True,
        trir=0.18,
        aramco_rigger_operator_cards_valid=True,
        third_party_lifting_certs_valid=True,
    )
    print(json.dumps(evaluate_tier_compliance(default_dossier), indent=2))


if __name__ == "__main__":
    main()
