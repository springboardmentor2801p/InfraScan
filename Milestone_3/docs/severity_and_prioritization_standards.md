# InfraScan – Severity Assessment & Maintenance Prioritization Standards (Milestone 3)

## 1. Regulatory & Engineering Basis
InfraScan's severity assessment engine synthesizes quantitative computer vision defect telemetry with recognized civil infrastructure codes:
- **ACI 224R-01:** Control of Cracking in Concrete Structures
- **FHWA Bridge Inspector's Reference Manual (BIRM)**
- **AASHTO Manual for Bridge Evaluation**

---

## 2. Damage Severity Categorization (Module 10)

| Severity Category | Max Crack Width ($w_{\max}$) | Crack Density ($\rho$) | Surface Defect Types | Action Trigger |
|---|---|---|---|---|
| **No Visible Damage** | $0.0 \text{ mm}$ | $0.0\%$ | None | Maintain standard cyclical inspection schedule. |
| **Minor** | $< 0.30 \text{ mm}$ (Hairline) | $< 0.50\%$ | Superficial surface discoloration | Routine surveillance; re-scan next cycle. |
| **Moderate** | $0.30 \text{ mm} - 1.00 \text{ mm}$ | $0.50\% - 2.00\%$ | Surface efflorescence, minor pitting | Seal crack surface to prevent moisture/chloride penetration. |
| **Severe** | $1.00 \text{ mm} - 2.50 \text{ mm}$ | $2.00\% - 5.00\%$ | Spalling cavity, exposed rebar risk | Priority engineering evaluation within 14 days; prepare epoxy repair. |
| **Critical** | $> 2.50 \text{ mm}$ | $> 5.00\%$ | Exposed reinforcement, structural cavitation | **Urgent Engineering Review**; immediate on-site structural forensics. |

> [!CAUTION]
> In strict accordance with the project specification: Visual damage alone is insufficient to determine structural integrity. Critical alerts indicate that a qualified professional engineering review is required, rather than automatically declaring a structure unsafe.

---

## 3. Maintenance Prioritization Categories (Module 16)

1. **Routine Monitoring (365-day SLA):** Asset condition is sound; no intervention required.
2. **Low Priority (180-day SLA):** Minor non-structural hairline cracking.
3. **Medium Priority (60-day SLA):** Moderate distress; crack sealing and water barrier maintenance.
4. **High Priority (14-day SLA):** Structural cracking requiring epoxy injection or patch repair.
5. **Urgent Engineering Review (3-day SLA):** Imminent risk of structural degradation or reinforcement compromise.
