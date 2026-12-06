from io import BytesIO
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile
from PIL import Image
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user, require_building_role
from app.models import (
    BuildingMember, Issue, IssueCategory, IssuePhoto, IssueStatus, IssueUrgency, MemberRole,
    Unit, User,
)
from app.schemas import IssueOut

router = APIRouter(prefix="/api/buildings/{building_id}/issues", tags=["okvare"])
RESIDENT_ROLES = (MemberRole.OWNER, MemberRole.TENANT)
MAX_PHOTO_BYTES = 5_000_000
IMAGE_TYPES = {"JPEG": "image/jpeg", "PNG": "image/png"}
Db = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]
Resident = Annotated[BuildingMember, Depends(require_building_role(*RESIDENT_ROLES))]


def visible_issues(db: Session, building_id: int, user_id: int):
    roles = set(db.scalars(select(BuildingMember.role).where(
        BuildingMember.building_id == building_id,
        BuildingMember.user_id == user_id,
    )))
    query = select(Issue).where(Issue.building_id == building_id)
    if MemberRole.MANAGER in roles:
        return query
    if not roles.intersection(RESIDENT_ROLES):
        raise HTTPException(403, "Za to dejanje nimate pravic.")
    return query.where(Issue.reported_by == user_id)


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
