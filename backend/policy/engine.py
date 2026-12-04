from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from pathlib import Path
from typing import Annotated, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator

Slug = Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9.-]{0,79}$")]
Nonnegative = Annotated[int, Field(strict=True, ge=0, le=100_000_000)]
FactName = Literal[
    "county", "electricity_provider", "gas_provider", "electric_account", "gas_account",
    "primary_residence", "dependent_claim", "electric_meter", "care_benefit",
    "recent_unemployment", "household_size", "annual_income",
]


class Facts(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    county: Literal["Los Angeles", "outside"] | None = None
    electricity_provider: Literal["sce", "ladwp", "other"] | None = None
    gas_provider: Literal["socalgas", "other"] | None = None
    electric_account: Literal["active_direct_in_name", "property_paid", "inactive", "other"] | None = None
    gas_account: Literal["active_direct_in_name", "submetered", "inactive", "other"] | None = None
    primary_residence: bool | None = None
    dependent_claim: Literal["none", "spouse", "other"] | None = None
    electric_meter: Literal["individual", "shared", "master"] | None = None
    care_benefit: bool | None = None
    recent_unemployment: bool | None = None
    household_size: Annotated[int, Field(ge=1, le=100)] | None = None
    annual_income: Nonnegative | None = None


class RuleBase(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Group(RuleBase):
    op: Literal["all", "any", "not", "when"]
    rules: list["Rule"] = Field(min_length=1, max_length=16)

    @model_validator(mode="after")
    def check_not_arity(self):
        if self.op == "not" and len(self.rules) != 1:
            raise ValueError("not requires exactly one operand")
        if self.op == "when" and len(self.rules) != 2:
            raise ValueError("when requires a precondition and a rule")
        return self


class Compare(RuleBase):
    op: Literal["eq", "in"]
    fact: FactName
    value: str | bool | int | list[str | bool | int]
    label: str = Field(min_length=1, max_length=160)

    @model_validator(mode="after")
    def check_operands(self):
        if (self.op == "in") != isinstance(self.value, list):
            raise ValueError("in requires a list and eq requires a scalar")
        values = self.value if isinstance(self.value, list) else [self.value]
        if not 1 <= len(values) <= 16:
            raise ValueError("Invalid number of comparison values")
        for value in values:
            Facts.model_validate({self.fact: value})
        return self


class Income(RuleBase):
    op: Literal["income_at_most"]
    limits: list[Nonnegative] = Field(min_length=1, max_length=16)
    additional: Nonnegative
    label: str = Field(min_length=1, max_length=160)


Rule = Annotated[Group | Compare | Income, Field(discriminator="op")]
Group.model_rebuild()


class Policy(RuleBase):
    program: Slug
    version: Slug
    title: str = Field(min_length=1, max_length=100)
    mode: Literal["draft", "referral_only", "synthetic"]
    sources: list[HttpUrl] = Field(max_length=8)
    effective_from: date | None = None
    effective_through: date | None = None
    provider: Compare | None = None
    referral_when: Rule | None = None
    eligibility: Rule | None = None

    @model_validator(mode="after")
    def check_policy_shape(self):
        if self.mode == "synthetic":
            if (not self.program.startswith("demo-") or self.sources or self.eligibility is None
                    or self.provider is None or self.effective_from or self.effective_through):
                raise ValueError("Synthetic policies require demo IDs, explicit rules and no official sources")
        elif not self.sources or self.program.startswith("demo-"):
            raise ValueError("Provider policies require official sources and non-demo IDs")
        if any(url.scheme != "https" or url.username or url.password for url in self.sources):
            raise ValueError("Policy sources must be HTTPS URLs without credentials")
        if self.mode == "draft" and (
            not self.effective_from or not self.effective_through
            or self.effective_through < self.effective_from
            or self.eligibility is None or self.provider is None
        ):
            raise ValueError("Screening drafts require a provider, rule and valid effective window")
        if self.provider and self.provider.fact not in {"electricity_provider", "gas_provider"}:
            raise ValueError("Provider must test the applicable utility service")
        if self.mode == "referral_only" and (self.eligibility or self.referral_when):
            raise ValueError("Referral-only policy cannot contain screening rules")
        return self


class RestrictedLoader(yaml.SafeLoader):
    def compose_node(self, parent, index):
        if self.check_event(yaml.AliasEvent):
            raise ValueError("YAML aliases are prohibited")
        depth = getattr(self, "_policy_depth", 0)
        if depth >= 22:
            raise ValueError("Policy nesting is too deep")
        self._policy_depth = depth + 1
        try:
            return super().compose_node(parent, index)
        finally:
            self._policy_depth = depth

    def construct_mapping(self, node, deep=False):
        keys = [key.value for key, _ in node.value if isinstance(key, yaml.ScalarNode)]
        if len(keys) != len(node.value) or len(keys) != len(set(keys)):
            raise ValueError("Policy keys must be unique scalars")
        return super().construct_mapping(node, deep=deep)


def load_policy(path: Path) -> Policy:
    raw = path.read_bytes()
    if len(raw) > 32_768:
        raise ValueError("Policy exceeds the maximum document size")
    return Policy.model_validate(yaml.load(raw, Loader=RestrictedLoader))


class Truth(StrEnum):
    TRUE = "true"
    FALSE = "false"
    UNKNOWN = "unknown"


def combine(op: str, values: list[Truth]) -> Truth:
    if op == "not":
        return {Truth.TRUE: Truth.FALSE, Truth.FALSE: Truth.TRUE, Truth.UNKNOWN: Truth.UNKNOWN}[values[0]]
    if op == "when":
        return values[1] if values[0] == Truth.TRUE else Truth.UNKNOWN
    decisive, fallback = (Truth.FALSE, Truth.TRUE) if op == "all" else (Truth.TRUE, Truth.FALSE)
    return decisive if decisive in values else Truth.UNKNOWN if Truth.UNKNOWN in values else fallback


def check(rule: Rule, facts: Facts) -> tuple[Truth, tuple[str, ...]]:
    if isinstance(rule, Group):
        children = [check(child, facts) for child in rule.rules]
        return combine(rule.op, [truth for truth, _ in children]), tuple(
            message for _, messages in children for message in messages
        )

    if isinstance(rule, Income):
        size, income = facts.household_size, facts.annual_income
        passed = None
        if size is not None and income is not None:
            limit = rule.limits[min(size, len(rule.limits)) - 1]
            limit += max(0, size - len(rule.limits)) * rule.additional
            passed = income <= limit
    else:
        value = getattr(facts, rule.fact)
        passed = None if value is None else (
            value in rule.value if rule.op == "in" else value == rule.value
        )
    truth = Truth.UNKNOWN if passed is None else Truth.TRUE if passed else Truth.FALSE
    return truth, (f"{rule.label} ({truth.value})",)


@dataclass(frozen=True)
class Outcome:
    disposition: Literal["true", "false", "unknown", "referral"]
    explanations: tuple[str, ...]
    sources: tuple[str, ...]


def screen(policy: Policy, facts: Facts, as_of: date, *, preview: bool = False,
           approved: bool = False) -> Outcome:
    sources = tuple(str(source) for source in policy.sources)

    def result(disposition, *messages):
        return Outcome(disposition, messages, sources)

    if policy.mode == "referral_only":
        return result("referral", "Contact the provider for this program.")
    if policy.mode == "draft" and not policy.effective_from <= as_of <= policy.effective_through:
        return result("referral", "No current policy version is pinned for this date.")
    if policy.mode == "draft" and not (preview or approved):
        return result("referral", "This policy version is awaiting human approval.")
    if facts.county == "outside":
        return result("referral", "Outside the Los Angeles County screening scope.")
    if facts.county is None:
        return result("unknown", "Confirm the household county.")
    provider, reasons = check(policy.provider, facts)
    if provider != Truth.TRUE:
        return result(provider.value, *reasons)
    if policy.referral_when:
        referral, referral_reasons = check(policy.referral_when, facts)
        if referral == Truth.TRUE:
            return result("referral", "Ask the provider to review this account or income exception.")
        if referral == Truth.UNKNOWN:
            return result("unknown", *referral_reasons)
    truth, reasons = check(policy.eligibility, facts)
    return result(truth.value, *reasons)
