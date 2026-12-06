from io import BytesIO
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile
from PIL import Image
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user, require_building_role
from app.models import (
    BuildingMember, Contractor, Issue, IssueCategory, IssueHistory, IssuePhoto, IssueStatus,
    IssueUrgency, MemberRole, Unit, User,
)
from app.schemas import (
    IssueActionWithNote, IssueAssignment, IssueContractorOut, IssueDetailOut,
    IssueHistoryOut, IssueOut, IssueTransition,
)

router = APIRouter(prefix="/api/buildings/{building_id}/issues", tags=["okvare"])
RESIDENT_ROLES = (MemberRole.OWNER, MemberRole.TENANT)
MAX_PHOTO_BYTES = 5_000_000
IMAGE_TYPES = {"JPEG": "image/jpeg", "PNG": "image/png"}
Db = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]
Resident = Annotated[BuildingMember, Depends(require_building_role(*RESIDENT_ROLES))]
Manager = Annotated[BuildingMember, Depends(require_building_role(MemberRole.MANAGER))]

TRANSITIONS = {
    "assign": ({IssueStatus.REPORTED}, IssueStatus.ASSIGNED),
    "start": ({IssueStatus.ASSIGNED, IssueStatus.REJECTED}, IssueStatus.IN_PROGRESS),
    "resolve": ({IssueStatus.IN_PROGRESS}, IssueStatus.RESOLVED),
    "confirm": ({IssueStatus.RESOLVED}, IssueStatus.CONFIRMED),
    "return": ({IssueStatus.RESOLVED}, IssueStatus.REJECTED),
}


def building_roles(db: Session, building_id: int, user_id: int) -> set[MemberRole]:
    return set(db.scalars(select(BuildingMember.role).where(
        BuildingMember.building_id == building_id,
        BuildingMember.user_id == user_id,
    )))


def visible_issues(db: Session, building_id: int, user_id: int, roles=None):
    if roles is None:
        roles = building_roles(db, building_id, user_id)
    query = select(Issue).where(Issue.building_id == building_id)
    if MemberRole.MANAGER in roles:
        return query
    filters = []
    if roles.intersection(RESIDENT_ROLES):
        filters.append(Issue.reported_by == user_id)
    if MemberRole.CONTRACTOR in roles:
        filters.append(Issue.contractor_id.in_(select(Contractor.id).where(Contractor.user_id == user_id)))
    if not filters:
        raise HTTPException(403, "Za to dejanje nimate pravic.")
    return query.where(or_(*filters))


def actor_actions(issue: Issue, user: User, roles: set[MemberRole], contractor_user_id: int | None):
    actions = []
    if MemberRole.MANAGER in roles:
        actions.append("assign")
    if MemberRole.CONTRACTOR in roles and contractor_user_id == user.id:
        actions.extend(("start", "resolve"))
    if roles.intersection(RESIDENT_ROLES) and issue.reported_by == user.id:
        actions.extend(("confirm", "return"))
    return actions


def building_contractors(building_id: int):
    membership = select(BuildingMember.id).where(
        BuildingMember.building_id == building_id,
        BuildingMember.role == MemberRole.CONTRACTOR,
        BuildingMember.user_id == Contractor.user_id,
    ).exists()
    return select(Contractor, User.full_name).join(User, User.id == Contractor.user_id).where(membership)


def assigned_contractor(db: Session, issue: Issue):
    return db.execute(
        select(Contractor.user_id, User.full_name)
        .join(User, User.id == Contractor.user_id)
        .where(Contractor.id == issue.contractor_id)
    ).one_or_none()


def photo_contents(photo: UploadFile) -> tuple[str, bytes]:
    data = photo.file.read(MAX_PHOTO_BYTES)
    if len(data) >= MAX_PHOTO_BYTES:
        raise HTTPException(413, "Fotografija mora biti manjša od 5 MB.")
    try:
        with Image.open(BytesIO(data), formats=list(IMAGE_TYPES)) as image:
            if image.width * image.height > 25_000_000:
                raise ValueError("Image exceeds pixel limit")
            content_type = IMAGE_TYPES[image.format]
            image.verify()
        with Image.open(BytesIO(data), formats=list(IMAGE_TYPES)) as image:
            image.load()
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as error:
        raise HTTPException(422, "Izberite veljavno fotografijo JPG ali PNG.") from error
    return content_type, data


def issue_out(issue: Issue, unit_label: str | None, has_photo: bool) -> IssueOut:
    return IssueOut(
        id=issue.id, title=issue.title, category=issue.category, urgency=issue.urgency,
        status=issue.status, unit_id=issue.unit_id, unit_label=unit_label,
        created_at=issue.created_at, has_photo=has_photo,
    )


@router.post("", response_model=IssueOut, status_code=201)
def create_issue(
    building_id: int, db: Db, resident: Resident,
    title: Annotated[str, Form(min_length=1, max_length=200)],
    category: Annotated[IssueCategory, Form()],
    urgency: Annotated[IssueUrgency, Form()],
    location: Annotated[str, Form(pattern="^(unit|common)$")],
    unit_id: Annotated[int | None, Form()] = None,
    photo: Annotated[UploadFile | None, File()] = None,
):
    title = title.strip()
    if not title:
        raise HTTPException(422, "Vnesite naslov okvare.")
    unit = None
    if location == "unit":
        unit = db.scalar(select(Unit).join(BuildingMember, BuildingMember.unit_id == Unit.id).where(
            Unit.id == unit_id, Unit.building_id == building_id,
            BuildingMember.building_id == building_id,
            BuildingMember.user_id == resident.user_id, BuildingMember.role.in_(RESIDENT_ROLES),
        ).limit(1))
        if unit is None:
            raise HTTPException(403, "Izberete lahko samo svoje stanovanje.")
    elif unit_id is not None:
        raise HTTPException(422, "Za skupni del ne izberite stanovanja.")
    contents = photo_contents(photo) if photo is not None else None
    issue = Issue(
        building_id=building_id, unit_id=unit_id, reported_by=resident.user_id,
        title=title, category=category, urgency=urgency, status=IssueStatus.REPORTED,
    )
    db.add(issue)
    db.flush()
    db.add(IssueHistory(issue_id=issue.id, changed_by=resident.user_id, to_status=issue.status))
    if contents:
        content_type, data = contents
        db.add(IssuePhoto(issue_id=issue.id, content_type=content_type, data=data))
    result = issue_out(issue, unit.label if unit else None, contents is not None)
    db.commit()
    return result


@router.get("", response_model=list[IssueOut])
def list_issues(building_id: int, db: Db, user: CurrentUser):
    query = (
        visible_issues(db, building_id, user.id)
        .add_columns(Unit.label, IssuePhoto.issue_id.is_not(None))
        .outerjoin(Unit, Unit.id == Issue.unit_id)
        .outerjoin(IssuePhoto, IssuePhoto.issue_id == Issue.id)
        .order_by(Issue.created_at.desc(), Issue.id.desc())
    )
    return [issue_out(issue, label, has_photo) for issue, label, has_photo in db.execute(query)]


@router.get("/contractors", response_model=list[IssueContractorOut])
def list_contractors(building_id: int, db: Db, manager: Manager):
    rows = db.execute(building_contractors(building_id).order_by(User.full_name, Contractor.id))
    return [
        IssueContractorOut(id=contractor.id, name=name, company_name=contractor.company_name)
        for contractor, name in rows
    ]


@router.get("/{issue_id}", response_model=IssueDetailOut)
def issue_detail(building_id: int, issue_id: int, db: Db, user: CurrentUser):
    roles = building_roles(db, building_id, user.id)
    query = (
        visible_issues(db, building_id, user.id, roles).where(Issue.id == issue_id)
        .add_columns(Unit.label, IssuePhoto.issue_id.is_not(None))
        .outerjoin(Unit, Unit.id == Issue.unit_id)
        .outerjoin(IssuePhoto, IssuePhoto.issue_id == Issue.id)
    )
    row = db.execute(query).one_or_none()
    if row is None:
        raise HTTPException(404, "Okvara ni na voljo.")
    issue, label, has_photo = row
    assignee = assigned_contractor(db, issue)
    actions = actor_actions(issue, user, roles, assignee.user_id if assignee else None)
    history = [
        IssueHistoryOut(
            from_status=event.from_status, to_status=event.to_status, actor_name=name,
            created_at=event.created_at, note=event.note,
        )
        for event, name in db.execute(
            select(IssueHistory, User.full_name).join(User, User.id == IssueHistory.changed_by)
            .where(IssueHistory.issue_id == issue.id).order_by(IssueHistory.created_at, IssueHistory.id)
        )
    ]
    if not history or history[0].from_status is not None:
        reporter_name = db.scalar(select(User.full_name).where(User.id == issue.reported_by))
        history.insert(0, IssueHistoryOut(
            from_status=None, to_status=IssueStatus.REPORTED, actor_name=reporter_name,
            created_at=issue.created_at, note=None,
        ))
    return IssueDetailOut(
        **issue_out(issue, label, has_photo).model_dump(),
        contractor_name=assignee.full_name if assignee else None,
        actions=[action for action in actions if issue.status in TRANSITIONS[action][0]],
        history=history,
    )


@router.post("/{issue_id}/transitions", status_code=204)
def transition_issue(building_id: int, issue_id: int, change: IssueTransition, db: Db, user: CurrentUser):
    roles = building_roles(db, building_id, user.id)
    query = visible_issues(db, building_id, user.id, roles).where(Issue.id == issue_id)
    issue = db.scalar(query.with_for_update())
    if issue is None:
        raise HTTPException(404, "Okvara ni na voljo.")
    assignee = assigned_contractor(db, issue)
    actions = actor_actions(issue, user, roles, assignee.user_id if assignee else None)
    if change.action not in actions:
        raise HTTPException(403, "Za to dejanje nimate pravic.")
    allowed_statuses, target = TRANSITIONS[change.action]
    if issue.status not in allowed_statuses:
        raise HTTPException(409, "Status okvare se je spremenil. Preverite trenutno stanje.")
    if isinstance(change, IssueAssignment):
        contractor = db.scalar(building_contractors(building_id).where(Contractor.id == change.contractor_id))
        if contractor is None:
            raise HTTPException(422, "Izberite serviserja te stavbe.")
        issue.contractor_id = contractor.id
    db.add(IssueHistory(
        issue_id=issue.id, changed_by=user.id, from_status=issue.status, to_status=target,
        note=change.note if isinstance(change, IssueActionWithNote) else None,
    ))
    issue.status = target
    db.commit()


@router.get("/{issue_id}/photo")
def get_photo(building_id: int, issue_id: int, db: Db, user: CurrentUser):
    visible = visible_issues(db, building_id, user.id).with_only_columns(Issue.id)
    photo = db.scalar(select(IssuePhoto).where(
        IssuePhoto.issue_id == issue_id, IssuePhoto.issue_id.in_(visible),
    ))
    if photo is None:
        raise HTTPException(404, "Fotografija ni na voljo.")
    return Response(
        photo.data, media_type=photo.content_type,
        headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"},
    )
