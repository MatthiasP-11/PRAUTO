"""Tier of a shop on the competitor list (flow C plan, section 4; owner, 23 Nov 2026).

  A = Funnelish confirmed, Proven competitor and Active
  B = Active, Funnelish confirmed or Probably Funnelish, not proven (owner, 27 Nov: was C)
  C = Proven competitor and Active, but not Funnelish confirmed (owner, 27 Nov: was B)
  D = everything else

Worked out from the row's "Status", "Proven competitor" and "Active / not active" columns. Flow B writes it
to the "Tier" column; flow C reads it to choose which pages to check first.
"""


def tier(status, proven, active):
    status, proven, active = ((x or "").strip() for x in (status, proven, active))
    fun = status == "Funnelish confirmed"
    prob = status.startswith("Probably Funnelish")
    is_proven = proven == "Proven competitor"
    if active != "Active":
        return "D"
    if fun and is_proven:
        return "A"
    # owner, 27 Nov: B and C switched. Funnelish shops that aren't proven (mostly dropshippers) come before proven
    # shops that aren't Funnelish (these can't give Ad 1, rule 1)
    if fun or prob:
        return "B"
    if is_proven:
        return "C"
    return "D"


def row_tier(row):
    """Tier of a row given as {column: value} (as sheet_state.listed() returns it)."""
    return tier(row.get("Status"), row.get("Proven competitor"), row.get("Active / not active"))
