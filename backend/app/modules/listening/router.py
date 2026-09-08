from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.modules.users.models.user import User
from app.modules.listening.models.listening import Listening, ListeningLevel, ListeningType
from app.modules.listening import service
from app.modules.listening.schemas import ListeningAnswerCreate, ListeningListResponse, ListeningResponse
from app.modules.listening.models.listening_answer import ListeningAnswer
from backend.app.modules.listening.models.listening_result import ListeningResult

router = APIRouter(
    prefix="/listenings",
    tags=["Listening"]
)


@router.get(
        "",
        response_mode=ListeningListResponse
        )
async def get_listenings(
    type: ListeningType | None = None,
    level: ListeningLevel | None = None,
    page: int = Query(1, ge = 1),
    limit: int = Query(10, ge = 1, le = 100),
    db:Session = Depends(get_db),
    user:User = Depends(get_current_user)
):
    return service.get_list(
        db=db,
        type=type,
        level=level,
        page=page,
        limit=limit
    )

@router.get(
    "/{listening_id}",
    response_model=ListeningResponse
)
def get_listeing(
    listening_id: UUID,
    db:Session = Depends(get_db),
    user:User = Depends(get_current_user)
):
    return service.get_by_id(db = db, listening_id = listening_id)

@router.post("/{listening_id}/answers")
async def save_listening_answer(
    listening_id: UUID,
    data: ListeningAnswerCreate,
    db:Session = Depends(get_db),
    user:User = Depends(get_current_user)
):
    listening = db.scalar(
        select(Listening).where(
            Listening.id == listening_id
        )
    )
    if not listening:
        raise HTTPException(
            status_code=404,
            detail="Listening not found"
        )

    if listening.type != ListeningType.PRACTICE:
        raise HTTPException(
            status_code=400,
            detail="Answers are only allowed for practice listening"
        )

    question = next(
            (
                q 
                for q in listening.questions 
                if q['id'] == data.question_id
            ),
            None,
        )
    if not question:
        raise HTTPException(
            status_code=400,
            detail="Invalid question"
        )

    if data.selected_answer not in question['options']:
        raise HTTPException(
            status_code=400,
            detail="Invalid answer option"
        )
    
    query = select(ListeningAnswer).where(
        ListeningAnswer.listening_id == listening_id,
        ListeningAnswer.user_id == user.id,
        ListeningAnswer.question_id == data.question_id
    )
    listening_answer = db.scalar(query)
    if listening_answer:
        listening_answer.selected_answer = data.selected_answer
    else:
        listening_answer = ListeningAnswer(
                user_id = user.id,
                listening_id = listening_id,
                question_id = data.question_id,
                selected_answer = data.selected_answer 
        )
        db.add(listening_answer) 
    
    db.commit()
    db.refresh(listening_answer)
    return listening_answer



@router.post("/{listening_id}/submit")
async def submit_listening(
    listening_id:UUID,
    db:Session = Depends(get_db),
    user:User = Depends(get_current_user),
    
):
    query1 = select(Listening).where(
        Listening.id == listening_id
    )
    listening = db.scalar(query1)

    if not listening:
        raise HTTPException(
            status_code=404,
            detail="listening not found"
        )

    if listening.type != ListeningType.PRACTICE:
        raise HTTPException(
            status_code=400,
            detail="Only practice listening can be submitted"
        )

    questions = listening.questions or []
    if not questions:
        raise HTTPException(
            status_code=400,
            detail="Listening has no questions"
        )
    
    
    answers = db.scalars(select(ListeningAnswer).where(
        ListeningAnswer.user_id == user.id,
        ListeningAnswer.listening_id == listening_id
    )).all()

    if len(answers) != len(questions):
        raise HTTPException(
            status_code=400,
            detail="All question must be answered before submmision"
        )

    #in future change this style for getting  good performance
    for question in questions:

        answer =next(
            (
                answer
                for answer in answers
                if answer.question_id == question['id']
            ), None
        )
        if not answer:
            raise HTTPException(
                status_code=400,
                detail="All question must be answered",
            )
        if answer.selected_answer == question['correct_answer']:
            correct_count += 1

    score = (
        correct_count / len(questions)
    )*100

    result = db.scalar(
        select(ListeningResult).where(
            ListeningResult.user_id == user.id,
            ListeningResult.listening_id == listening_id,

        )
    )
    if result:
        result.score = score
    else:
        result = ListeningResult(
            user_id = user.id,
            listening_id = listening_id,
            score = score
        )
        db.add(result)
    db.commit()
    db.refresh(result)

    return {
        "listening_id": listening_id,
        "total_questions": len(questions),
        "correct_answers": correct_count,
        "score": score
    }