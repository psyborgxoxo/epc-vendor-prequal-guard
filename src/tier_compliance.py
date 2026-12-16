from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, Field

TierLevel = Literal[1, 2, 3]


class VendorDossier(BaseModel):
    """Structured vendor readiness payload evaluated against Tier 1-3 gates."""

    company_name: str = "Lusail Vertex Company"
    client_name: str
    tier: TierLevel
    reference_date: date = Field(default_factory=date.today)
    renewal_warning_days: int = 30

    # Statutory boolean flags
    cr_valid: bool = True
    zatca_vat_valid: bool = True
    gosi_valid: bool = True
    chamber_of_commerce_valid: bool = True

    # Optional ISO & statutory expiry dates (YYYY-MM-DD)
    cr_expiry: date | None = None
    zatca_expiry: date | None = None
    gosi_expiry: date | None = None
    iso_certifications: list[str] = Field(default_factory=list)
    iso_expiries: dict[str, date] = Field(default_factory=dict)

    # Tier-specific credentials
    aramco_vendor_id: str | None = None
    sabic_ariba_registered: bool = False
    sabic_code_of_conduct_signed: bool = False
    group_ccc_valid: bool = False
    group_ccc_expiry: date | None = None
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


def _check_expiry(
    label: str,
    expiry_date: date | None,
    ref_date: date,
    warning_days: int,
    failures: list[str],
    warnings: list[str],
) -> None:
    if expiry_date is None:
        return
    if expiry_date < ref_date:
        failures.append(f"{label} expired on {expiry_date.isoformat()}.")
    elif expiry_date <= ref_date + timedelta(days=warning_days):
        days_left = (expiry_date - ref_date).days
        warnings.append(f"{label} expires in {days_left} days ({expiry_date.isoformat()}).")


def evaluate_tier_compliance(dossier: VendorDossier) -> dict:
    """Deterministically validate a vendor dossier and certificate expiries."""
    policy = TIER_POLICIES[dossier.tier]
    failures: list[str] = []
    warnings: list[str] = []
    ref_date = dossier.reference_date

    # Statutory status checks
    if not dossier.cr_valid:
        failures.append("Commercial Registration (CR) is missing or expired.")
    if not dossier.zatca_vat_valid:
        failures.append("ZATCA / VAT registration certificate is missing or expired.")
    if not dossier.gosi_valid:
        failures.append("GOSI social insurance certificate is missing or expired.")
    if not dossier.chamber_of_commerce_valid:
        failures.append("Chamber of Commerce membership is inactive.")

    # Statutory expiry checks
    _check_expiry("Commercial Registration (CR)", dossier.cr_expiry, ref_date, dossier.renewal_warning_days, failures, warnings)
    _check_expiry("ZATCA / VAT certificate", dossier.zatca_expiry, ref_date, dossier.renewal_warning_days, failures, warnings)
    _check_expiry("GOSI certificate", dossier.gosi_expiry, ref_date, dossier.renewal_warning_days, failures, warnings)

    # ISO presence & expiry checks
    normalized_isos = {iso.strip().upper() for iso in dossier.iso_certifications}
    normalized_iso_expiries = {k.strip().upper(): v for k, v in dossier.iso_expiries.items()}
    for req_iso in policy.required_isos:
        iso_key = req_iso.upper()
        if iso_key not in normalized_isos:
            failures.append(f"Missing mandatory certification: {req_iso}.")
        else:
            _check_expiry(
                req_iso,
                normalized_iso_expiries.get(iso_key),
                ref_date,
                dossier.renewal_warning_days,
                failures,
                warnings,
            )

    # Safety TRIR threshold
    if dossier.trir > policy.max_trir:
        failures.append(
            f"TRIR {dossier.trir:.2f} exceeds Tier {policy.tier} limit of {policy.max_trir:.2f}."
        )

    # Tier-specific gates
    is_sabic = "SABIC" in dossier.client_name.upper()
    if policy.require_aramco_vendor_id and not (dossier.aramco_vendor_id or "").strip():
        failures.append("Saudi Aramco Vendor ID is required for Tier 1 submissions.")

    if policy.require_sabic_onboarding and is_sabic:
        if not dossier.sabic_ariba_registered:
            failures.append("SABIC SAP Ariba SLP registration is incomplete.")
        if not dossier.sabic_code_of_conduct_signed:
            failures.append("SABIC Supplier Code of Conduct acknowledgement is missing.")

    if policy.require_group_ccc:
        if not dossier.group_ccc_valid:
            failures.append("Group Cybersecurity Compliance Certificate (CCC) is missing or expired.")
        else:
            _check_expiry(
                "Group Cybersecurity Compliance Certificate (CCC)",
                dossier.group_ccc_expiry,
                ref_date,
                dossier.renewal_warning_days,
                failures,
                warnings,
            )

    if policy.require_field_lifting_cards:
        if not dossier.aramco_rigger_operator_cards_valid:
            failures.append("Valid Aramco-certified rigger/operator cards are required for Tier 3.")
        if not dossier.third_party_lifting_certs_valid:
            failures.append("Third-party crane and lifting gear inspection certificates are missing.")

    status = "PASS" if not failures else "REJECTED"
    return {
        "stage": "STAGE_1_PREQUAL",
        "evaluated_on": ref_date.isoformat(),
        "company_name": dossier.company_name,
        "client_name": dossier.client_name,
        "priority_account": "PRIORITY_1_SABIC" if is_sabic else f"TIER_{policy.tier}_STANDARD",
        "tier": policy.tier,
        "tier_label": policy.label,
        "status": status,
        "passed": len(failures) == 0,
        "failures": failures,
        "warnings": warnings,
    }


def export_stage1_handoff(result: dict, output_path: str | Path = "stage1_prequal_output.json") -> Path:
    """Write standardized Stage 1 compliance output for Stage 2 and Command UI consumption."""
    target = Path(output_path)
    target.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate Tier 1-3 pre-qualification compliance.")
    parser.add_argument("--tier", type=int, choices=[1, 2, 3], required=True, help="Target contracting tier (1, 2, or 3)")
    parser.add_argument("--client", type=str, default="SABIC", help="Target client name")
    parser.add_argument("--export", type=str, default="stage1_prequal_output.json", help="Output JSON hand-off path")
    args = parser.parse_args()

    default_dossier = VendorDossier(
        client_name=args.client,
        tier=args.tier,  # type: ignore[arg-type]
        cr_expiry=date(2027, 12, 31),
        zatca_expiry=date(2027, 6, 30),
        gosi_expiry=date(2027, 3, 31),
        iso_certifications=["ISO 9001", "ISO 14001", "ISO 45001"],
        iso_expiries={
            "ISO 9001": date(2027, 9, 15),
            "ISO 14001": date(2027, 9, 15),
            "ISO 45001": date(2027, 9, 15),
        },
        aramco_vendor_id="10121275",
        sabic_ariba_registered=True,
        sabic_code_of_conduct_signed=True,
        group_ccc_valid=True,
        group_ccc_expiry=date(2027, 8, 1),
        trir=0.18,
        aramco_rigger_operator_cards_valid=True,
        third_party_lifting_certs_valid=True,
    )
    result = evaluate_tier_compliance(default_dossier)
    saved_path = export_stage1_handoff(result, args.export)
    print(json.dumps(result, indent=2))
    print(f"\n[Export] Saved Stage 1 hand-off artifact -> {saved_path.resolve()}")


if __name__ == "__main__":
    main()
