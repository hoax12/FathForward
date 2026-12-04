"""Approved fictional inputs for public portfolio mode."""

PERSONAS = {
    "alex": {"county": "Los Angeles", "electricity_provider": "sce", "gas_provider": "socalgas"},
    "jordan": {"county": "Los Angeles", "electricity_provider": "ladwp", "gas_provider": "socalgas",
               "gas_account": "submetered"},
    "sam": {"county": "outside", "electricity_provider": "other", "gas_provider": "other"},
}

PUBLIC_NUMERIC_CHOICES = {
    "household_size": {1, 2, 3, 4},
    "annual_income": {25000, 32000, 48000, 70000},
}

EXTRACTION_EXAMPLES = (
    {
        "id": "separate-providers",
        "title": "Separate utility providers",
        "message": "For this fictional household, electricity comes from LADWP and natural gas comes from SoCalGas.",
        "proposals": {"electricity_provider": "ladwp", "gas_provider": "socalgas"},
    },
    {
        "id": "monthly-income",
        "title": "Stated monthly income",
        "message": "Our fictional household has recurring gross income of $2,500 per month.",
        "proposals": {"annual_income": 30000},
    },
    {
        "id": "conflicting-size",
        "title": "Conflicting household size",
        "message": "Two people live in this fictional home. Another note says five. Neither count is confirmed.",
        "proposals": {},
    },
)
