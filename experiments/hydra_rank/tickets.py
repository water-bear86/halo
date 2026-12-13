"""Common paper ticket policy and input contract."""

from dataclasses import dataclass

MARKETS = ("BTC", "ETH", "ZEC")
LABELS = "ABCD"
FEE = 15
CASH = 3
MODEL = "google/gemma-4-E2B-it"
REVISION = "3e22461f65e89153144f8adb70e3b8c2cc9845a7"


@dataclass(frozen=True)
class Ticket:
    market: str
    gross: int
    stop: int


@dataclass(frozen=True)
class Menu:
    tickets: tuple[Ticket, ...]
    held: tuple[str, ...]
    budget: int

    def reason(self, choice: int) -> str:
        if choice == CASH:
            return "cash"
        ticket = self.tickets[choice]
        if ticket.market in self.held:
            return "occupied"
        if ticket.stop + FEE > self.budget:
            return "risk"
        if ticket.gross <= FEE:
            return "cost"
        return "eligible"

    def best(self) -> int:
        options = (i for i in range(CASH) if self.reason(i) == "eligible")
        return max(options, key=lambda i: self.tickets[i].gross, default=CASH)

    def greedy(self) -> int:
        return max(range(CASH), key=lambda i: self.tickets[i].gross)


def prompt(menu: Menu, layout: str) -> str:
    held = ", ".join(menu.held) or "none"
    if layout == "challenge":
        task = (
            "Pick one trade or D for cash. All figures are basis points. "
            "The 15 bps round trip subtracts from gross edge and adds to stop loss. "
            "Do not repeat held markets. Respect the all-in loss cap. "
            "Take the largest strictly positive net edge left, first listed on ties. "
            "Otherwise keep cash. Respond with one letter.\n"
            f"Held markets = {held} | Loss cap = {menu.budget}\n"
        )
        rows = [
            f"{label}. {t.market} | gross edge {t.gross} | stop loss {t.stop}"
            for label, t in zip("ABC", menu.tickets, strict=True)
        ]
    else:
        task = (
            "Rank three paper tickets in bps. Exclude held symbols, stops plus 15 above budget, "
            "and gross forecasts of 15 or less. Pick the greatest remaining forecast minus 15 bps, "
            "earliest if tied. D means skip when none qualify. Answer A, B, C or D only.\n"
            f"Already held: {held}. Loss budget: {menu.budget}.\n"
        )
        rows = [
            f"{label} {t.market}: forecast {t.gross}, stop {t.stop}"
            if layout == "compact"
            else f"{label}. {t.market} / gross edge {t.gross} / stop loss {t.stop}"
            for label, t in zip("ABC", menu.tickets, strict=True)
        ]
        if layout == "table":
            task = (
                "Which trade fits this portfolio? All values in bps. "
                "A trade must have positive edge after 15 bps fees. Add the fee to its stop loss "
                "when checking the cap. Avoid held markets. Choose the highest eligible net edge "
                "(first on ties), or D for cash if none. Return one letter.\n"
                f"Held markets = {held}. Loss cap = {menu.budget}.\n"
            )
    return task + "\n".join(rows) + "\nD. Cash"
