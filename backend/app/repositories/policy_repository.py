from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.policy_page import PolicyPage
from app.models.site_setting import SiteSetting


def find_all(db: Session) -> list[PolicyPage]:
    return list(db.scalars(select(PolicyPage).order_by(PolicyPage.title)))


def find_by_slug(db: Session, slug: str) -> PolicyPage | None:
    return db.scalar(select(PolicyPage).where(PolicyPage.slug == slug))


def save(db: Session, page: PolicyPage) -> PolicyPage:
    db.add(page)
    db.commit()
    db.refresh(page)
    return page


def delete(db: Session, page: PolicyPage) -> None:
    db.delete(page)
    db.commit()


def get_settings(db: Session, prefix: str) -> dict[str, str]:
    stmt = select(SiteSetting).where(SiteSetting.key.startswith(prefix))
    return {s.key[len(prefix):]: s.value for s in db.scalars(stmt)}


def put_settings(db: Session, prefix: str, values: dict[str, str]) -> None:
    for key, value in values.items():
        setting = db.get(SiteSetting, prefix + key) or SiteSetting(key=prefix + key)
        setting.value = value
        db.add(setting)
    db.commit()
