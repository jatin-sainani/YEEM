from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import CategoryRule


def apply_category_rules(db: Session, merchant_norm: str) -> str | None:
    statement = (
        select(CategoryRule)
        .where(CategoryRule.active.is_(True))
        .order_by(CategoryRule.priority.asc(), CategoryRule.id.asc())
    )
    for rule in db.scalars(statement):
        pattern = rule.pattern.lower().strip()
        if pattern and pattern in merchant_norm:
            return rule.category
    return None


def save_category_rule(db: Session, merchant_norm: str, category: str) -> CategoryRule:
    rule = CategoryRule(pattern=merchant_norm, category=category, priority=100, active=True)
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule

