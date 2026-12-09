"""Session bookkeeping: consecutive rounds and cumulative scoring."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Session:
    """A series of rounds played one after another."""

    round_scores: list[int] = field(default_factory=list)

    @property
    def rounds_played(self) -> int:
        return len(self.round_scores)

    @property
    def round_number(self) -> int:
        """Number of the round currently being played (1-based)."""
        return self.rounds_played + 1

    @property
    def total_score(self) -> int:
        return sum(self.round_scores)

    @property
    def best_score(self) -> int:
        return max(self.round_scores, default=0)

    def finish_round(self, score: int) -> bool:
        """Record a finished round. Returns True when it beats the session best."""
        is_best = score > self.best_score
        self.round_scores.append(score)
        return is_best
