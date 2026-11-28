from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlmodel import Session, select

from app.core.audit import dispatch_audit_log
from app.core.database import get_session
from app.dependencies.auth import get_current_user
from app.models.membership import Membership, RoleEnum
from app.models.organization import Organization, generate_slug
from app.models.user import User
from app.schemas.organization import (
    OrganizationCreate,
    OrganizationOut,
    OrganizationUpdate,
)


router = APIRouter()


@router.post("", response_model=OrganizationOut, status_code=status.HTTP_201_CREATED)
def create_organization(
    payload: OrganizationCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    org = Organization(
        name=payload.name,
        slug=generate_slug(payload.name),
        description=payload.description,
    )
    session.add(org)
    session.flush()

    membership = Membership(
        user_id=current_user.id,
        organization_id=org.id,
        role=RoleEnum.owner,
    )
    session.add(membership)
    session.commit()
    session.refresh(org)

    dispatch_audit_log(
        "organization_created",
        str(current_user.id),
        str(org.id),
        f"slug={org.slug}",
    )

    return org


@router.get("", response_model=list[OrganizationOut])
def list_my_organizations(
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    memberships = session.exec(
        select(Membership).where(Membership.user_id == current_user.id)
    ).all()

    org_ids = [membership.organization_id for membership in memberships]

    if not org_ids:
        return []

    organizations = session.exec(
        select(Organization)
        .where(Organization.id.in_(org_ids))
        .order_by(Organization.created_at)
        .offset(offset)
        .limit(limit)
    ).all()

    return organizations


@router.get("/{organization_id}", response_model=OrganizationOut)
def get_organization(
    organization_id: str,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    organization = session.get(Organization, organization_id)

    if not organization:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found",
        )

    membership = session.exec(
        select(Membership).where(
            Membership.user_id == current_user.id,
            Membership.organization_id == organization_id,
        )
    ).first()

    if not membership:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found",
        )

    return organization


@router.patch("/{organization_id}", response_model=OrganizationOut)
def update_organization(
    organization_id: str,
    payload: OrganizationUpdate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    organization = session.get(Organization, organization_id)

    if not organization:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found",
        )

    membership = session.exec(
        select(Membership).where(
            Membership.user_id == current_user.id,
            Membership.organization_id == organization_id,
        )
    ).first()

    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this organization",
        )

    if membership.role not in [RoleEnum.owner, RoleEnum.admin]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission for this action",
        )

    if payload.name is not None:
        organization.name = payload.name

    if payload.description is not None:
        organization.description = payload.description

    session.add(organization)
    session.commit()
    session.refresh(organization)

    dispatch_audit_log(
        "organization_updated",
        str(current_user.id),
        str(organization.id),
        "fields=name,description",
    )

    return organization


@router.delete("/{organization_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_organization(
    organization_id: str,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    organization = session.get(Organization, organization_id)

    if not organization:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found",
        )

    membership = session.exec(
        select(Membership).where(
            Membership.user_id == current_user.id,
            Membership.organization_id == organization_id,
        )
    ).first()

    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this organization",
        )

    if membership.role != RoleEnum.owner:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission for this action",
        )

    memberships = session.exec(
        select(Membership).where(
            Membership.organization_id == organization_id
        )
    ).all()

    for membership_item in memberships:
        session.delete(membership_item)

    session.delete(organization)
    session.commit()

    dispatch_audit_log(
        "organization_deleted",
        str(current_user.id),
        str(organization.id),
        "cascade=memberships",
    )