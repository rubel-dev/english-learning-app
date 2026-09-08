from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.modules.speaking.models.speaking_challenge import SpeakingChallenge
from app.modules.speaking.models.speaking_submission import SpeakingSubmission
from app.modules.speaking.schemas import SpeakingAvailabilityResponse, SpeakingAvailabilityUpdate, SpeakingCallResponse, SpeakingMyVideosResponse, SpeakingSubmissionCreate, SpeakingSubmissionResponse, SpeakingVideosResponse
from app.modules.users.models.user import User
from sqlalchemy.exc import IntegrityError
from uuid import UUID

from backend.app.modules.speaking.models.speaking_call import SpeakingCall
router = APIRouter(
    prefix="/speaking",
    tags=["Speaking"]
)

#challenge part
@router.get("/challenge")
def get_speaking_challenge(
    db:Session = Depends(get_db),
    user:User = Depends(get_current_user)
):
     
    speaking_challenge = db.scalar(
        select(SpeakingChallenge)
        .where(SpeakingChallenge.id.not_in(
            select (SpeakingSubmission.speaking_challenge_id)
            .where(SpeakingSubmission.user_id == user.id)
        ))
        .order_by(func.random())
        .limit(1)
    )
    if not speaking_challenge:
        raise HTTPException(
            status_code=404,
            detail="speaking not found"
        )
    return speaking_challenge


@router.post(
        '/challenge/{speaking_challenge_id}/submit',
        response_model = SpeakingSubmissionResponse,
        status_code=201


             )
def submit_speaking_challenge(
    speaking_challenge_id: UUID, 
    data: SpeakingSubmissionCreate,
    db:Session = Depends(get_db),
    user:User = Depends(get_current_user)
):
    speaking_challenge = db.scalar(
        select(SpeakingChallenge).where(
            SpeakingChallenge.id == speaking_challenge_id
        )
    )
    if not speaking_challenge:
        raise HTTPException(
            status_code=404,
            detail="speaking challenge not found"
        )
    existing_submission = db.scalar(
        select(SpeakingSubmission).where(
            SpeakingSubmission.user_id == user.id,
            SpeakingSubmission.speaking_challenge_id == speaking_challenge_id,
        )
    )

    if existing_submission:
        raise HTTPException(
            status_code=409,
            detail="You have already submitted this speaking challenge",
        )
    if data.is_global_published:
        # We cannot verify YouTube visibility in MVP.
        # Frontend/API documentation should inform the user.
        pass
    
    speaking_submission = SpeakingSubmission(
        speaking_challenge_id = speaking_challenge_id,
        user_id =  user.id,
        youtube_url = data.youtube_url,
        submitted_at = datetime.now(timezone.utc),
        is_global_published = data.is_global_published  
    )
    db.add(speaking_submission)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="You have already submitted this speaking challenge"
        )
     
    db.refresh(speaking_submission)
    return SpeakingSubmissionResponse(
        id = speaking_submission.id,
        challenge_id = speaking_submission.speaking_challenge_id,
        youtube_url=speaking_submission.youtube_url,
        submitted_at= speaking_submission.submitted_at,
        is_global_published= speaking_submission.is_global_published

    )


#my videos part 

@router.get("/my-videos", response_model=list[SpeakingVideosResponse])
def get_my_videos(
    db:Session = Depends(get_db),
    user:User = Depends(get_current_user), 
):
    my_videos = db.execute(
        select(
            SpeakingSubmission.youtube_url,
            SpeakingSubmission.speaking_challenge_id,
            SpeakingChallenge.scenario,
            SpeakingSubmission.is_global_published,
            SpeakingSubmission.submitted_at,
        )
        .join(
            SpeakingChallenge,
            SpeakingSubmission.speaking_challenge_id == SpeakingChallenge.id,
             
        )
        .where(
            SpeakingSubmission.user_id == user.id
        )
        .order_by(
            SpeakingSubmission.submitted_at.desc()
        )
    ).all()
    return  [
        SpeakingMyVideosResponse(
            youtube_url=row.youtube_url,
            speaking_challenge_id=row.speaking_challenge_id,
            scenario=row.scenario,
            is_global_published=row.is_global_published,
            submitted_at=row.submitted_at,
        )
        for row in my_videos
    ]


@router.patch(
        "/submissions/{submission_id}/publish",
        response_model= SpeakingSubmissionResponse
              )
def toggle_speaking_video_publish(
    submission_id:UUID,
    db:Session = Depends(get_db),
    user:User = Depends(get_current_user) 
):
    submission = db.scalar(
        select(SpeakingSubmission).where(
            SpeakingSubmission.id == submission_id,
            SpeakingSubmission.user_id == user.id
        )
    )
    if not submission:
        raise HTTPException(
            status_code=404,
            detail="speaking submission is not found"
        )
    submission.is_global_published = (
        not submission.is_global_published
    )
    db.commit()
    db.refresh(submission)
    return SpeakingSubmissionResponse(
        id=submission.id,
        challenge_id = submission.speaking_challenge_id,
        youtube_url=submission.youtube_url,
        submitted_at=submission.submitted_at,
        is_global_published=submission.is_global_published
    )



@router.get("/videos", response_model=list[SpeakingVideosResponse])
def get_global_speaking_videos(
    db:Session = Depends(get_db),
    user:User = Depends(get_current_user)
):
    videos = db.execute(
        select(
            SpeakingSubmission.youtube_url,
            SpeakingSubmission.speaking_challenge_id,
            SpeakingChallenge.scenario,
            SpeakingSubmission.is_global_published,
            SpeakingSubmission.submitted_at,
        )
        .join(
            SpeakingChallenge,
            SpeakingSubmission.speaking_challenge_id == SpeakingChallenge.id,
             
        )
        .where(
            SpeakingSubmission.is_global_published.is_(True)
        ).order_by(
            SpeakingSubmission.submitted_at.desc()
        )
    ).all()
    return  [
        SpeakingVideosResponse(
            youtube_url=row.youtube_url,
            speaking_challenge_id=row.speaking_challenge_id,
            scenario=row.scenario,
            is_global_published=row.is_global_published,
            submitted_at=row.submitted_at,
        )
        for row in videos
    ]
    


@router.patch(
    "/availability",
    response_model= SpeakingAvailabilityResponse,
)
def update_speaking_availability(
    data: SpeakingAvailabilityUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    user.is_available_for_speaking = data.is_available
    db.commit()
    db.refresh(user)

    return SpeakingAvailabilityResponse(
        is_available_for_speaking= user.is_available_for_speaking
    )
 


@router.post(
        "/calls/match",
        response_model=SpeakingCallResponse
             ) #still need some change for race condition index unique
def find_matching_partner(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    # 1. Current user must not already be reserved/busy
    existing_call = db.scalar(
        select(SpeakingCall.id)
        .where(
            or_(
                SpeakingCall.caller_id == user.id,
                SpeakingCall.receiver_id == user.id,
            ),
            SpeakingCall.status.in_(["pending", "active"]),
        )
        .limit(1)
    )

    if existing_call:
        raise HTTPException(
            status_code=409,
            detail="You already have a pending or active speaking call",
        )

    # 2. Find and lock one available candidate
    candidate = db.scalar(
        select(User)
        .where(
            User.id != user.id,
            User.is_available_for_speaking.is_(True),

            ~select(SpeakingCall.id)
            .where(
                or_(
                    SpeakingCall.caller_id == User.id,
                    SpeakingCall.receiver_id == User.id,
                ),
                SpeakingCall.status.in_(["pending", "active"]),
            )
            .exists(),
        )
        .with_for_update(skip_locked=True)
        .limit(1)
    )

    if not candidate:
        raise HTTPException(
            status_code=404,
            detail="No speaking partner is currently available",
        )

    # 3. Candidate is locked, so reserve them immediately
    speaking_call = SpeakingCall(
        caller_id=user.id,
        receiver_id=candidate.id,
        status="pending",
        requested_at=datetime.now(timezone.utc),
    )

    db.add(speaking_call)
    db.commit()
    db.refresh(speaking_call)

    return speaking_call
        

@router.post(
        "/calls/{call_id}/accept",
        response_model= SpeakingCallResponse
        )
def accept_call(
    call_id:UUID,
    db:Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    call = db.scalar(
        select(SpeakingCall)
        .where(
            SpeakingCall.id == call_id, 

        )
        .with_for_update()
    )
    if not call:
        raise HTTPException(
            status_code=404,
            detail="Speaking call not found"
        )
    if call.receiver_id != user.id:
        raise HTTPException(
            status_code=403,
            detail = "You are not the receiver of this call"
        )

    if call.status != 'pending':
        raise HTTPException(
            status_code=409,
            detail=(
                f"Call cannot be accepted from "
                f"status '{call.status}'"
            )
        )
    call.status = "accepted"
    db.commit()
    db.refresh(call)
    awaitable_message = {
        "type": "call_accepted",
        "call_id": str(call.id)
    }
    return call



@router.post(
    "/calls/{call_id}/reject",
    response_model=SpeakingCallResponse,
)
def reject_call(
    call_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    call = db.scalar(
        select(SpeakingCall)
        .where(
            SpeakingCall.id == call_id
        )
        .with_for_update()
    )

    if not call:
        raise HTTPException(
            status_code=404,
            detail="Speaking call not found",
        )

    if call.receiver_id != user.id:
        raise HTTPException(
            status_code=403,
            detail="You are not the receiver",
        )

    if call.status != "pending":
        raise HTTPException(
            status_code=409,
            detail="Only pending calls can be rejected",
        )

    call.status = "rejected"

    db.commit()
    db.refresh(call)

    return call


@router.post(
    "/calls/{call_id}/cancel",
    response_model=SpeakingCallResponse,
)
def cancel_call(
    call_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    call = db.scalar(
        select(SpeakingCall)
        .where(
            SpeakingCall.id == call_id
        )
        .with_for_update()
    )

    if not call:
        raise HTTPException(
            status_code=404,
            detail="Speaking call not found",
        )

    if call.caller_id != user.id:
        raise HTTPException(
            status_code=403,
            detail="Only the caller can cancel the call",
        )

    if call.status != "pending":
        raise HTTPException(
            status_code=409,
            detail="Only pending calls can be canceled",
        )

    call.status = "canceled"

    db.commit()
    db.refresh(call)

    return call

@router.post(
    "/calls/{call_id}/start",
    response_model=SpeakingCallResponse,
)
def start_call(
    call_id: UUID,
    db: Session = Depends(get_db),
    user: User  = Depends(get_current_user)
):
    call = db.scalar(
        select(SpeakingCall)
        .where(
            SpeakingCall.id == call.id
        )
        .with_for_update()
    )
    if not call: 
        raise HTTPException(
            status_code=404,
            detail="Speaking call not found"
        )
    if user.id not in (
         call.caller_id,
         call.receiver_id
    ):
        raise HTTPException(
            status_code=403,
            detail= " your are not the part of this call",
        )
    if call.status != "accepted":
        raise HTTPException(
            status_code=409,
            detail = (
                "Call must be accpeted before "
                "it can become active"
            )
        )
    call.status = "active"
    call.started_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(call)
    return call


@router.post(
    "/calls/{call_id}/end",
    response_model=SpeakingCallResponse,
)
def end_call(
    call_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    call = db.scalar(
        select(SpeakingCall)
        .where(
            SpeakingCall.id == call_id
        )
        .with_for_update()
    )

    if not call:
        raise HTTPException(
            status_code=404,
            detail="Speaking call not found",
        )

    if user.id not in (
        call.caller_id,
        call.receiver_id,
    ):
        raise HTTPException(
            status_code=403,
            detail="You are not part of this call",
        )

    if call.status != "active":
        raise HTTPException(
            status_code=409,
            detail="Only active calls can be ended",
        )

    call.status = "ended"
    call.ended_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(call)

    return call