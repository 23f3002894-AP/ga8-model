"""
Formal Z3 Constraint Model for Meridian Logistics Night Shift Assignment Brief
Instance: FG-D9309537F6
"""

import json
import os
import re
from z3 import Int, If, Optimize, Or, Sum, sat

INSTANCE = "FG-D9309537F6"

MACHINES = ["M1", "M2", "M3", "M4", "M5", "M6"]
JOBS = [f"J{i}" for i in range(1, 19)]

# Running cost per job per line (verified against prose brief)
COST = {
    "J1":  {"M1": 9,  "M2": 9,  "M3": 12, "M4": 3,  "M5": 10, "M6": 12},
    "J2":  {"M1": 10, "M2": 7,  "M3": 1,  "M4": 9,  "M5": 12, "M6": 12},
    "J3":  {"M1": 12, "M2": 1,  "M3": 12, "M4": 7,  "M5": 11, "M6": 13},
    "J4":  {"M1": 9,  "M2": 7,  "M3": 13, "M4": 11, "M5": 13, "M6": 2},
    "J5":  {"M1": 1,  "M2": 9,  "M3": 12, "M4": 9,  "M5": 11, "M6": 11},
    "J6":  {"M1": 13, "M2": 12, "M3": 13, "M4": 13, "M5": 3,  "M6": 11},
    "J7":  {"M1": 7,  "M2": 7,  "M3": 12, "M4": 7,  "M5": 10, "M6": 3},
    "J8":  {"M1": 11, "M2": 7,  "M3": 8,  "M4": 9,  "M5": 2,  "M6": 9},
    "J9":  {"M1": 1,  "M2": 13, "M3": 13, "M4": 13, "M5": 12, "M6": 13},
    "J10": {"M1": 11, "M2": 10, "M3": 1,  "M4": 11, "M5": 7,  "M6": 7},
    "J11": {"M1": 1,  "M2": 10, "M3": 13, "M4": 2,  "M5": 10, "M6": 7},
    "J12": {"M1": 1,  "M2": 9,  "M3": 10, "M4": 13, "M5": 13, "M6": 10},
    "J13": {"M1": 11, "M2": 2,  "M3": 10, "M4": 9,  "M5": 12, "M6": 12},
    "J14": {"M1": 9,  "M2": 11, "M3": 9,  "M4": 2,  "M5": 12, "M6": 12},
    "J15": {"M1": 1,  "M2": 8,  "M3": 11, "M4": 9,  "M5": 11, "M6": 10},
    "J16": {"M1": 11, "M2": 9,  "M3": 8,  "M4": 8,  "M5": 11, "M6": 3},
    "J17": {"M1": 13, "M2": 3,  "M3": 9,  "M4": 11, "M5": 11, "M6": 9},
    "J18": {"M1": 13, "M2": 10, "M3": 1,  "M4": 11, "M5": 8,  "M6": 11},
}

# Section B reconciled with Section F & G (J5 provisional bar from M1 is WAIVED)
ELIGIBILITY = {
    "J1":  ["M2", "M4", "M5", "M6"],
    "J2":  ["M3", "M4", "M6"],
    "J3":  ["M2", "M3", "M5", "M6"],
    "J4":  ["M1", "M4", "M6"],
    "J5":  ["M1", "M2", "M3", "M4"],
    "J6":  ["M1", "M5"],
    "J7":  ["M1", "M6"],
    "J8":  ["M2", "M4", "M5", "M6"],
    "J9":  ["M1", "M2", "M3"],
    "J10": ["M2", "M3", "M4", "M5"],
    "J11": ["M1", "M3", "M4", "M5"],
    "J12": ["M1", "M2", "M4", "M6"],
    "J13": ["M2", "M6"],
    "J14": ["M2", "M3", "M4", "M6"],
    "J15": ["M1", "M5", "M6"],
    "J16": ["M2", "M6"],
    "J17": ["M2", "M3", "M5", "M6"],
    "J18": ["M1", "M2", "M3", "M6"],
}

# Section C: Separations
CONFLICTS = [
    ("J13", "J6"),
    ("J5", "J7"),
    ("J10", "J13"),
    ("J7", "J8"),
    ("J2", "J6"),
]

# Section D: Tier precedence (first job sits on strictly lower tier number than second)
PRECEDENCE = [
    ("J12", "J4"),
    ("J12", "J13"),
    ("J13", "J10"),
    ("J5", "J7"),
]


def solve():
    opt = Optimize()
    # Decision variables: tier number 1..6 corresponding to M1..M6
    assign = {j: Int(j) for j in JOBS}

    # Section B + G: Clearances (each job assigned to one cleared machine)
    for j in JOBS:
        allowed_tiers = [MACHINES.index(m) + 1 for m in ELIGIBILITY[j]]
        opt.add(Or([assign[j] == t for t in allowed_tiers]))

    # Section A: Line capacity <= 4 jobs per machine
    for t in range(1, len(MACHINES) + 1):
        opt.add(Sum([If(assign[j] == t, 1, 0) for j in JOBS]) <= 4)

    # Section E2: Audit staffing -- M2 (tier 2) runs EXACTLY 3 jobs
    opt.add(Sum([If(assign[j] == 2, 1, 0) for j in JOBS]) == 3)

    # Section C: Separations
    for a, b in CONFLICTS:
        opt.add(assign[a] != assign[b])

    # Section D: Tier precedence
    for hi, lo in PRECEDENCE:
        opt.add(assign[hi] < assign[lo])

    # Objective: minimize total running cost
    job_costs = []
    for j in JOBS:
        c_expr = COST[j]["M1"]
        for idx in range(1, len(MACHINES)):
            m = MACHINES[idx]
            c_expr = If(assign[j] == idx + 1, COST[j][m], c_expr)
        job_costs.append(c_expr)
    total_cost = Sum(job_costs)
    opt.minimize(total_cost)

    if opt.check() != sat:
        raise RuntimeError("No feasible schedule found!")

    model = opt.model()
    solution = {j: MACHINES[model[assign[j]].as_long() - 1] for j in JOBS}
    obj_val = sum(COST[j][solution[j]] for j in JOBS)
    return solution, obj_val


def verify_against_brief(solution, obj_val, brief_path):
    with open(brief_path, "r", encoding="utf-8") as f:
        raw = json.load(f)
    brief = raw["brief"]
    data = raw["data"]

    assert raw["instance"] == INSTANCE

    # Verify prose cost lines match COST
    for line in brief.splitlines():
        m = re.match(r"^\s*(J\d+):\s+(M1=\d+.*)$", line)
        if m:
            job = m.group(1)
            for pair in m.group(2).split():
                mach, val = pair.split("=")
                assert COST[job][mach] == int(val), f"Cost mismatch {job} {mach}"
                assert data["cost"][job][mach] == int(val), f"Data cost mismatch {job} {mach}"

    # Verify prose clearances match ELIGIBILITY (and highlight data diff)
    for line in brief.splitlines():
        m = re.match(r"^- (J\d+) is cleared for: (.*)\.$", line)
        if m:
            job = m.group(1)
            cleared = [x.strip() for x in m.group(2).split(",")]
            assert ELIGIBILITY[job] == cleared, f"Eligibility mismatch {job}"
            if data["eligibility"][job] != cleared:
                print(f"Reconciled diff on {job}: data={data['eligibility'][job]} vs brief={cleared}")

    # Verify solution constraints
    assert set(solution.keys()) == set(JOBS)
    counts = {m: 0 for m in MACHINES}
    for j, m in solution.items():
        assert m in ELIGIBILITY[j], f"{j} on {m} not cleared"
        counts[m] += 1
    for m, c in counts.items():
        assert c <= 4, f"{m} exceeds capacity 4: {c}"
    assert counts["M2"] == 3, f"M2 must have 3 jobs, got {counts['M2']}"
    for a, b in CONFLICTS:
        assert solution[a] != solution[b], f"Conflict violated: {a}, {b}"
    for hi, lo in PRECEDENCE:
        assert MACHINES.index(solution[hi]) < MACHINES.index(solution[lo]), f"Precedence violated: {hi} < {lo}"
    assert obj_val <= data["objective_target"], f"Objective {obj_val} > target {data['objective_target']}"
    print("ALL VERIFICATION CHECKS PASSED! Machine counts:", counts)


if __name__ == "__main__":
    sol, obj = solve()
    brief_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "formal_brief.json")
    if os.path.exists(brief_file):
        verify_against_brief(sol, obj, brief_file)
    print(json.dumps({"instance": INSTANCE, "assignment": sol, "objective": obj}, indent=2))
