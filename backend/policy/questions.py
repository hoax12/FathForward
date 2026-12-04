"""Question selection for the restricted policy tree."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date

from policy.engine import Compare, FactName, Facts, Group, Income, Policy, Rule, Truth, check, screen


@dataclass(frozen=True)
class Prompt:
    text: str
    sensitivity: int = 0
    burden: int = 1


PROMPTS: dict[FactName, Prompt] = {
    "county": Prompt("Is your fictional household in Los Angeles County?"),
    "electricity_provider": Prompt("Who provides electricity for this household?"),
    "gas_provider": Prompt("Who provides natural gas for this household?"),
    "electric_account": Prompt("Which best describes the electricity account?", burden=2),
    "gas_account": Prompt("Which best describes the gas account?", burden=2),
    "primary_residence": Prompt("Is this the household's primary residence?"),
    "dependent_claim": Prompt("Is the applicant claimed as a tax dependent?", sensitivity=2),
    "electric_meter": Prompt("How is the home metered for electricity?", burden=2),
    "care_benefit": Prompt("Is anyone in the household enrolled in an assistance program listed by the provider?", sensitivity=2),
    "recent_unemployment": Prompt("Was the applicant recently unemployed?", sensitivity=2),
    "household_size": Prompt("How many people live in the household?", sensitivity=1),
    "annual_income": Prompt("What is the gross annual household income in whole dollars?", sensitivity=3, burden=3),
}
ORDER = {fact: index for index, fact in enumerate(PROMPTS)}


@dataclass(frozen=True)
class Dependency:
    fact: FactName
    rule: str
    program: str


def dependencies(policy: Policy) -> tuple[Dependency, ...]:
    def walk(rule: Rule, path: str):
        if isinstance(rule, Group):
            for index, child in enumerate(rule.rules):
                yield from walk(child, f"{path}.{index}")
        elif isinstance(rule, Compare):
            yield Dependency(rule.fact, path, policy.program)
        else:
            for fact in ("household_size", "annual_income"):
                yield Dependency(fact, path, policy.program)

    result = [Dependency("county", "coverage", policy.program)]
    for name, rule in (("provider", policy.provider), ("referral", policy.referral_when),
                       ("eligibility", policy.eligibility)):
        if rule is not None:
            result.extend(walk(rule, name))
    return tuple(result)


def open_facts(rule: Rule, facts: Facts) -> set[FactName]:
    if check(rule, facts)[0] != Truth.UNKNOWN:
        return set()
    if isinstance(rule, Income):
        return {name for name in ("household_size", "annual_income") if getattr(facts, name) is None}
    if isinstance(rule, Compare):
        return {rule.fact}
    if rule.op == "when":
        condition, value = rule.rules
        status = check(condition, facts)[0]
        if status == Truth.FALSE:
            return set()
        if status == Truth.UNKNOWN:
            return open_facts(condition, facts)
        return open_facts(value, facts)
    return set().union(*(open_facts(child, facts) for child in rule.rules))


def select_question(policies: list[Policy], facts: Facts, skipped: set[str], as_of: date, *,
                    strategy: str = "adaptive", preview: bool = False,
                    approved: frozenset[tuple[str, str]] = frozenset()) -> dict | None:
    open_decisions: dict[str, set[str]] = defaultdict(set)
    rule_refs: dict[str, set[str]] = defaultdict(set)
    for policy in policies:
        outcome = screen(policy, facts, as_of, preview=preview,
                         approved=(policy.program, policy.version) in approved)
        if outcome.disposition != "unknown":
            continue
        if facts.county is None:
            active = {"county"}
            prefixes = ("coverage",)
        elif check(policy.provider, facts)[0] == Truth.UNKNOWN:
            active = open_facts(policy.provider, facts)
            prefixes = ("provider",)
        else:
            active = open_facts(policy.eligibility, facts)
            prefixes = ("eligibility", "referral")
            if policy.referral_when:
                active |= open_facts(policy.referral_when, facts)
        for dependency in dependencies(policy):
            if (dependency.fact in active and dependency.fact not in skipped
                    and getattr(facts, dependency.fact) is None
                    and dependency.rule.startswith(prefixes)):
                open_decisions[dependency.fact].add(policy.title)
                rule_refs[dependency.fact].add(f"{policy.program}:{dependency.rule}")

    if not open_decisions:
        return None
    if strategy == "static":
        chosen = min(open_decisions, key=ORDER.__getitem__)
    else:
        candidates = set(open_decisions)
        # Offline experiment only. Delay income facts only when every affected
        # decision also has an open categorical route.
        if strategy == "categorical_first" and "care_benefit" in open_decisions:
            categorical = open_decisions["care_benefit"]
            candidates -= {fact for fact in ("annual_income", "household_size")
                           if fact in candidates and open_decisions[fact] <= categorical}
        chosen = min(candidates, key=lambda fact: (
            -len(open_decisions[fact]), PROMPTS[fact].sensitivity, PROMPTS[fact].burden, ORDER[fact],
        ))
    affected = sorted(open_decisions[chosen])
    return {
        "fact": chosen,
        "prompt": PROMPTS[chosen].text,
        "why": f"This answer may change the preliminary screen for {', '.join(affected)}.",
        "programs": affected,
        "rules": sorted(rule_refs[chosen]),
    }
