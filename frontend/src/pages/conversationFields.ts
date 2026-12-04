import type { Facts, FactValue } from '../lib/conversation'

type Option = [Exclude<FactValue, null>, string]
interface Field { label: string; choices?: Option[]; min?: number; max?: number }
export const fields: Record<string, Field> = {
  county: { label: 'County', choices: [['Los Angeles', 'Los Angeles County'], ['outside', 'Outside Los Angeles County']] },
  electricity_provider: { label: 'Electricity provider', choices: [['sce', 'Southern California Edison'], ['ladwp', 'LADWP'], ['other', 'Other electricity provider']] },
  gas_provider: { label: 'Gas provider', choices: [['socalgas', 'SoCalGas'], ['other', 'Other gas provider or no gas service']] },
  electric_account: { label: 'Electricity account', choices: [['active_direct_in_name', 'Active direct account in my name'], ['property_paid', 'Paid by a property manager'], ['inactive', 'Inactive'], ['other', 'Another arrangement']] },
  gas_account: { label: 'Gas account', choices: [['active_direct_in_name', 'Active direct account in my name'], ['submetered', 'Submetered'], ['inactive', 'Inactive'], ['other', 'Another arrangement']] },
  primary_residence: { label: 'Primary residence', choices: [[true, 'Yes'], [false, 'No']] },
  dependent_claim: { label: 'Tax dependent status', choices: [['none', 'Not claimed'], ['spouse', 'Claimed by spouse'], ['other', 'Claimed by someone else']] },
  electric_meter: { label: 'Electric meter', choices: [['individual', 'Individual'], ['shared', 'Shared'], ['master', 'Master meter']] },
  care_benefit: { label: 'Qualifying household assistance', choices: [[true, 'Yes'], [false, 'No']] },
  recent_unemployment: { label: 'Recent unemployment', choices: [[true, 'Yes'], [false, 'No']] },
  household_size: { label: 'Household size', min: 1, max: 100 },
  annual_income: { label: 'Gross annual household income', min: 0, max: 100000000 },
}

export const personas: { name: string; summary: string; facts: Facts }[] = [
  { name: 'Alex', summary: 'Electricity and gas in LA County', facts: { county: 'Los Angeles', electricity_provider: 'sce', gas_provider: 'socalgas' } },
  { name: 'Jordan', summary: 'LADWP electricity and a gas account', facts: { county: 'Los Angeles', electricity_provider: 'ladwp', gas_provider: 'socalgas', gas_account: 'submetered' } },
  { name: 'Sam', summary: 'A household outside the demo area', facts: { county: 'outside', electricity_provider: 'other', gas_provider: 'other' } },
]

export function display(fact: string, value: FactValue) {
  return fields[fact]?.choices?.find(([choice]) => choice === value)?.[1] ?? String(value ?? 'Unknown')
}
