from sqlalchemy import event
from sqlalchemy.orm import Session, with_loader_criteria

from app.tenancy.mixin import TenantMixin

TENANT_KEY = "gym_id"


class TenantViolation(RuntimeError):
    pass


def bind_tenant(db: Session, gym_id: int) -> None:
    db.info[TENANT_KEY] = gym_id


@event.listens_for(Session, "do_orm_execute")
def _filter_by_tenant(state) -> None:
    gym_id = state.session.info.get(TENANT_KEY)
    if gym_id is None or state.is_insert:
        return
    state.statement = state.statement.options(
        with_loader_criteria(TenantMixin, lambda cls: cls.gym_id == gym_id, include_aliases=True)
    )


@event.listens_for(Session, "before_flush")
def _stamp_tenant(session: Session, _ctx, _instances) -> None:
    gym_id = session.info.get(TENANT_KEY)
    if gym_id is None:
        return
    for obj in session.new:
        if isinstance(obj, TenantMixin):
            if obj.gym_id is None:
                obj.gym_id = gym_id
            elif obj.gym_id != gym_id:
                raise TenantViolation(
                    f"{type(obj).__name__} pertenece a otro gimnasio."
                )
