def calculate_survival_rate(alive_count: int, total_planted: int) -> float:
    if alive_count < 0:
        raise ValueError("alive_count must be non-negative")
    if total_planted < 0:
        raise ValueError("total_planted must be non-negative")
    if total_planted <= 0:
        return 0.0
    return round((alive_count / total_planted) * 100, 2)


def validate_monitoring_counts(alive: int, dead: int, missing: int, total_planted: int) -> None:
    counts = {"alive": alive, "dead": dead, "missing": missing}
    for name, value in counts.items():
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise ValueError(f"{name}_count must be a non-negative integer")
    if total_planted < 0:
        raise ValueError("total_seedlings_planted must be non-negative")
    if alive + dead + missing > total_planted:
        raise ValueError("alive, dead, and missing counts cannot exceed total seedlings planted")
