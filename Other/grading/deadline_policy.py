"""Deadline policy shared by the worker and the independent gradebook.

Keep the copy in course-admin identical; test_deadlines.py checks this.
"""
import datetime as dt
from decimal import Decimal


def timestamp(value):
    result = dt.datetime.fromisoformat(value.replace('Z', '+00:00'))
    if result.tzinfo is None:
        raise ValueError('Deadline and receipt time need a timezone')
    return result


def assess_submission(hw, created_at, score, deadline=None):
    """Apply the cap first, then the penalty for each started 24-hour period.

    A personal extension shifts both deadlines by the same amount.
    Without a soft deadline this preserves the original all-or-zero policy.
    """
    received = timestamp(created_at)
    original_hard = timestamp(hw['deadline'])
    hard = timestamp(deadline) if deadline else original_hard
    late = received > hard
    days = 0
    penalty = Decimal(0)
    if hw.get('soft_deadline'):
        soft = timestamp(hw['soft_deadline']) + (hard - original_hard)
        if received > soft:
            elapsed = received - soft
            day = dt.timedelta(days=1)
            days = elapsed // day + int(elapsed % day != dt.timedelta(0))
            penalty = Decimal(str(hw['late_penalty_per_day'])) * days
    capped = min(Decimal(10), max(Decimal(0), Decimal(str(score))))
    credited = Decimal(0) if late else max(Decimal(0), capped - penalty)
    return {
        'status': 'late' if late else 'graded',
        'late_days': days,
        'late_penalty': float(penalty),
        'credited_score': float(round(credited, 2)),
    }
