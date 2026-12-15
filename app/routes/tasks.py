from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, col, select

from app.core.audit import dispatch_audit_log
from app.core.database import get_session
from app.core.deps import get_current_user
from app.models import Membership, Project, Task, User
from app.models.membership import RoleEnum
from app.models.task import TaskPriority, TaskStatus
from app.schemas.task import TaskCreate, TaskOut, TaskUpdate

router = APIRouter()


def _check_project_access(user_id: str, project_id: str, session: Session):
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Projeto não encontrado")

    membership = session.exec(
        select(Membership).where(
            Membership.organization_id == project.organization_id,
            Membership.user_id == user_id,
        )
    ).first()

    if not membership:
        raise HTTPException(
            status_code=403,
            detail="Sem autorização para acessar este projeto",
        )

    return project, membership


def _require_role(membership, allowed_roles):
    if membership.role not in allowed_roles:
        raise HTTPException(
            status_code=403,
            detail="Sem autorização para realizar esta ação",
        )


def _check_assignee(assignee_id: str | None, organization_id: str, session: Session):
    if assignee_id is None:
        return

    member = session.exec(
        select(Membership).where(
            Membership.organization_id == organization_id,
            Membership.user_id == assignee_id,
        )
    ).first()

    if not member:
        raise HTTPException(
            status_code=400,
            detail="O responsável deve ser membro da organização",
        )


@router.post("", response_model=TaskOut, status_code=201)
def create_task(
    payload: TaskCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    project, membership = _check_project_access(current_user.id, payload.project_id, session)
    _require_role(
        membership,
        {RoleEnum.owner, RoleEnum.admin, RoleEnum.member},
    )
    _check_assignee(payload.assignee_id, project.organization_id, session)

    task = Task(**payload.model_dump())
    session.add(task)
    session.commit()
    session.refresh(task)

    dispatch_audit_log(
        "task_created",
        str(current_user.id),
        str(task.id),
        f"project_id={task.project_id}",
    )

    return task


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


@router.get("", response_model=list[TaskOut])
def list_tasks(
    project_id: str,
    status_filter: TaskStatus | None = Query(None, alias="status"),
    priority: TaskPriority | None = Query(None),
    assignee_id: str | None = Query(None),
    q: str | None = Query(None, max_length=100),
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    _check_project_access(current_user.id, project_id, session)

    statement = select(Task).where(Task.project_id == project_id)

    if status_filter is not None:
        statement = statement.where(Task.status == status_filter)

    if priority is not None:
        statement = statement.where(Task.priority == priority)

    if assignee_id:
        statement = statement.where(Task.assignee_id == assignee_id)

    if q and q.strip():
        pattern = f"%{_escape_like(q.strip())}%"
        statement = statement.where(col(Task.title).ilike(pattern, escape="\\"))

    tasks = session.exec(
        statement.order_by(Task.created_at, Task.id).offset(offset).limit(limit)
    ).all()

    return tasks


@router.patch("/{task_id}", response_model=TaskOut)
def update_task(
    task_id: str,
    payload: TaskUpdate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada")

    project, membership = _check_project_access(current_user.id, task.project_id, session)
    _require_role(
        membership,
        {RoleEnum.owner, RoleEnum.admin, RoleEnum.member},
    )

    changes = payload.model_dump(exclude_unset=True)

    if "assignee_id" in changes:
        _check_assignee(changes["assignee_id"], project.organization_id, session)

    for key, value in changes.items():
        setattr(task, key, value)

    task.updated_at = datetime.now(timezone.utc)

    session.add(task)
    session.commit()
    session.refresh(task)

    dispatch_audit_log(
        "task_updated",
        str(current_user.id),
        str(task.id),
        (f"project_id={task.project_id}; fields={','.join(sorted(changes))}"),
    )

    return task


@router.delete("/{task_id}", status_code=204)
def delete_task(
    task_id: str,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada")

    _, membership = _check_project_access(current_user.id, task.project_id, session)
    _require_role(
        membership,
        {RoleEnum.owner, RoleEnum.admin},
    )

    actor_id = str(current_user.id)
    target_id = str(task.id)
    project_id = str(task.project_id)

    session.delete(task)
    session.commit()

    dispatch_audit_log(
        "task_deleted",
        actor_id,
        target_id,
        f"project_id={project_id}",
    )
