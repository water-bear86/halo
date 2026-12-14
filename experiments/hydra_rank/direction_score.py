"""Score three-way directional predictions and reproduce a paper ledger without inference."""

import hashlib
import json
import random
import statistics
from collections import Counter, defaultdict
from dataclasses import asdict
from datetime import UTC, datetime, timedelta

from direction import ACTIONS, BUDGET, RETRO, SEEDS, label_for, opportunities, order_for, paths, prompt, read_month
from replay import account
from tickets import FEE, MARKETS


def eligible(sig):
    return sig.stop + FEE <= BUDGET


def stamp(month, bar):
    return (datetime(2026, int(month), 1, tzinfo=UTC) + timedelta(minutes=15 * bar)).strftime("%Y-%m-%dT%H:%MZ")


def panel(folder, months):
    data = {}
    cases = {}
    for month in months:
        books = read_month(folder, month)
        data[month] = books
        limit = 7 * 96 if month in RETRO else None
        for key, c, sig in opportunities(books, month, limit):
            cases[key] = (month, c, sig)
    return data, cases


def examples(cases, seed, *, words=False):
    for key, (_, _, sig) in cases.items():
        if eligible(sig):
            order = order_for(key, seed)
            yield key, ACTIONS if words else order, prompt(sig, order, words=words)


def save_inputs(cases, path, fit_texts, *, words=False):
    seen = set()
    with path.open("x") as f:
        for key, (_, _, sig) in cases.items():
            if eligible(sig):
                text = sig.text()
                if text in fit_texts or text in seen:
                    raise ValueError("Duplicate indicator string " + key)
                seen.add(text)
                f.write(
                    json.dumps(
                        {
                            "key": key,
                            "signal": asdict(sig),
                            "inputs": [prompt(sig, order_for(key, s), words=words) for s in SEEDS],
                        }
                    )
                    + "\n"
                )
    return hashlib.sha256(path.read_bytes()).hexdigest()


def majority(votes):
    counts = Counter(votes)
    if len(votes) != 3 or not set(votes) <= set(ACTIONS):
        raise ValueError("Invalid votes")
    return counts.most_common(1)[0][0] if len(counts) < 3 else "skip"


def benchmark(sig, kind):
    if kind == "follow":
        if abs(sig.hour) <= FEE:
            return "skip"
        return "long" if sig.hour > 0 else "short"
    if kind == "confirmed":
        if sig.true_range_percent >= 150 and sig.volume_percent >= 100:
            if sig.breakout > 0 and sig.rsi > 50:
                return "long"
            if sig.breakout < 0 and sig.rsi < 50:
                return "short"
        return "skip"
    if kind != "cash":
        raise ValueError("Missing comparator")
    return "skip"


def classification(decisions, truth):
    if not decisions.keys() == truth.keys():
        raise ValueError("Unmatched decisions")
    table = {a: {b: 0 for b in ACTIONS} for a in ACTIONS}
    for k, expected in truth.items():
        table[expected][decisions[k]] += 1
    scores = [table[a][a] / sum(table[a].values()) for a in ACTIONS]
    return {
        "count": len(truth),
        "confusion": table,
        "macro_recall_pct": 100 * statistics.mean(scores),
        "accuracy_pct": 100 * sum(table[a][a] for a in ACTIONS) / len(truth),
        "predictions": dict(Counter(decisions.values())),
    }


def decision_score(votes, truth):
    records = []
    for i, seed in enumerate(SEEDS):
        decisions = {k: v[i] for k, v in votes.items()}
        records.append(dict(seed=seed, **classification(decisions, truth)))
    chosen = {k: majority(v) for k, v in votes.items()}
    score = {
        "draws": records,
        "mean_macro_recall_pct": statistics.mean(r["macro_recall_pct"] for r in records),
        "unanimous": sum(len(set(x)) == 1 for x in votes.values()),
        "majority": classification(chosen, truth),
    }
    return score, chosen


def roll(cases, outcomes, decisions):
    fills = []
    log = []
    slots = defaultdict(list)
    for key, (month, c, sig) in cases.items():
        slots[month, c].append((key, sig))
    for (month, c), items in slots.items():
        if len(items) != 3:
            raise ValueError("Every clock must include all three markets")
        held = {x["market"] for x in fills if x["month"] == month and x["end"] > c}
        allowed = True
        for key, sig in sorted(items, key=lambda row: (MARKETS.index(row[1].market) - c // 4) % 3):
            action = decisions.get(key)
            reason = "filled"
            if not eligible(sig):
                if action is not None:
                    raise ValueError("Risk filter bypassed")
                reason = "risk"
            elif action not in ACTIONS:
                raise ValueError("Missing action")
            elif action == "skip":
                reason = "skip"
            elif sig.market in held:
                reason = "held"
            elif not allowed:
                reason = "priority"
            else:
                fill = outcomes[key][action]
                if fill["side"] != (1 if action == "long" else -1) or fill["start"] != c + 1:
                    raise ValueError("Choice and execution disagree")
                fills.append(dict(month=month, key=key, **fill))
                allowed = False
            log.append(
                {
                    "key": key,
                    "market": sig.market,
                    "decision": stamp(month, c),
                    "held": sorted(held),
                    "action": action,
                    "reason": reason,
                }
            )
    return fills, log


def portfolio(cases, outcomes, decisions):
    fills, log = roll(cases, outcomes, decisions)
    unique = sorted({s[0] for s in cases.values()})
    groups = {m: account([x for x in fills if x["month"] == m]) for m in unique}
    summary = account([dict(f, end=int(f["month"]) * 3100 + f["end"]) for f in fills])
    summary.update(
        prior_opposite=sum(cases[f["key"]][2].hour * f["side"] < 0 for f in fills),
        long=sum(f["side"] == 1 for f in fills),
        cost_usd=FEE * len(fills) / 10,
        gross_usd=summary["usd"] + FEE * len(fills) / 10,
        reasons=dict(Counter(d["reason"] for d in log)),
        monthly=groups,
    )
    return {"summary": summary, "ledger": log, "fills": fills}


def equal_count(left, right):
    # Subsample realized trades within each arm without reconstructing other positions.
    n = min(len(left), len(right))
    if n == 0:
        return {"count": 0}
    rng = random.Random(127)
    result = {"count": n}
    for label, arm in (("a", left), ("b", right)):
        nets = sorted(sum(t["net"] for t in rng.sample(arm, n)) for _ in range(500))
        result[label] = [nets[i] for i in (12, 249, 487)]
    return result


def evaluate(data, cases, predictions):
    outcomes = {key: paths(data[m], c, sig) for key, (m, c, sig) in cases.items() if eligible(sig)}
    truth = {k: label_for(both) for k, both in outcomes.items()}
    choices = {}
    scores = {}
    for name, rows in predictions.items():
        scores[name], choices[name] = decision_score(rows, truth)
    for ref in ("follow", "confirmed", "cash"):
        choices[ref] = {k: benchmark(s, ref) for k, (_, _, s) in cases.items() if eligible(s)}
        scores[ref] = classification(choices[ref], truth)
    books = {name: portfolio(cases, outcomes, decisions) for name, decisions in choices.items()}
    stock = books["stock"]["summary"]
    for name in predictions:
        scores[name]["separate_portfolios"] = [
            portfolio(cases, outcomes, {k: v[i] for k, v in predictions[name].items()})["summary"]
            for i in range(len(SEEDS))
        ]
        summary = books[name]["summary"]
        summary["gate"] = summary["fills"] > stock["fills"] and summary["losing_bps"] <= stock["losing_bps"]
        summary["equal_count"] = {
            ref: equal_count(books[name]["fills"], books[ref]["fills"]) for ref in ("stock", "follow", "confirmed")
        }
    return {"truth": truth, "forecasts": predictions, "scores": scores, "books": books}
