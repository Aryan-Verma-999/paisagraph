"""Rebuild one synthetic ledger per browser request. No shared mutable allocations."""
import csv
from pathlib import Path
import networkx as nx

STATEMENT = Path(__file__).parent / "fixtures" / "credits.csv"
# Approved paise, merchant, statement coverage, order label.
ORDERS = {
    "PG-1042": (249900, "Demo Store", True, "Headphones"),
    "PG-1043": (249900, "Demo Store", False, "Keyboard"),
    "PG-1044": (200000, "Demo Store", True, "Backpack"),
    "PG-1045": (100000, "Market", True, "Shoes"),
    "PG-1046": (100000, "Market", True, "Jacket"),
}


def rows():
    return list(csv.DictReader(STATEMENT.read_text().splitlines()))


def reconcile(records, choice=None):
    graph = nx.DiGraph()
    for case, (amount, merchant, covered, item) in ORDERS.items():
        graph.add_node(case, amount=amount, merchant=merchant, covered=covered, item=item)
    duplicates = 0
    for record in records:
        tx = record["transaction"]
        if tx in graph:
            if graph.nodes[tx].get("record") != record:
                raise ValueError("Conflicting transaction identity")
            duplicates += 1
            continue
        amount = int(record["amount_paise"])
        if amount <= 0:
            raise ValueError("Expected a positive INR credit")
        graph.add_node(tx, record=dict(record), amount=amount)
        candidates = [case for case in ORDERS if
                      graph.nodes[case]["covered"]
                      and record["account"] == "DEMO-4082"
                      and "2026-10-13" <= record["date"] <= "2026-10-20"
                      and graph.nodes[case]["merchant"] == record["merchant"]
                      and (not record["reference"] or record["reference"] == case)]
        selected = candidates[0] if len(candidates)==1 and record["reference"] else None
        if tx=="CR-04" and choice in candidates:
            selected = choice
        for case in candidates:
            graph.add_edge(tx, case, relation="allocated" if case==selected else
                           "excluded" if selected else "candidate")
    graph.graph["duplicates"] = duplicates
    for case in ORDERS:
        order = graph.nodes[case]
        incoming = graph.in_edges(case, data="relation")
        credits = sorted(tx for tx, _, rel in incoming if rel=="allocated")
        pending = sorted(tx for tx, _, rel in incoming if rel=="candidate")
        paid = sum(graph.nodes[tx]["amount"] for tx in credits)
        verified = order["covered"] and credits and not pending and paid<=order["amount"]
        order.update(credits=credits, pending=pending,
                     due=order["amount"]-paid if verified else None)
    return graph
