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
