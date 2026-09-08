
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app.modules.listening.models.listening import ListeningLevel, ListeningType
 

class ListeningQuestion(BaseModel):
    id: str = Field(min_length=1, max_length=100)
    question: str = Field(min_length=1)
    options: list[str] = Field(min_length=2)
    correct_answer: str = Field(min_length=1)

    @model_validator(mode="after")
    def validate_correct_answer(self):
        if self.correct_answer not in self.options:
            raise ValueError("correct_answer must exist in options")
        return self


class ListeningSegment(BaseModel):
    id: str = Field(min_length=1, max_length=100)
    start: float = Field(ge=0)
    end: float = Field(gt=0)
    transcript: str

    @model_validator(mode="after")
    def validate_time_range(self):
        if self.end <= self.start:
            raise ValueError("end must be greater than start")
        return self


class ListeningImport(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    embedded_link: str
    type: ListeningType
    level: ListeningLevel | None = None

    questions: list[ListeningQuestion] | None = None
    segments: list[ListeningSegment] | None = None

    @model_validator(mode="after")
    def validate_content(self):
        if self.type == ListeningType.PRACTICE:
            if not self.level:
                raise ValueError("Practice listening requires a level")

            if not self.questions:
                raise ValueError("Practice listening requires questions")

            if not self.segments:
                raise ValueError("Practice listening requires segments")

        if self.type == ListeningType.ENJOY:
            if self.level is not None:
                raise ValueError("Enjoy listening cannot have a level")

        return self
    

class ListeningQuestionResponse(BaseModel):
    id:int
    question:str
    options:list[str]

class ListeningSegmentResponse(BaseModel):
    id:int
    start:float
    end: float
    transcript: str

class ListeningResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    description: str | None
    embedded_link:str
    type: ListeningType
    level: ListeningLevel | None
    questions: list[ListeningQuestionResponse] | None
    segments : list[ListeningSegmentResponse] | None

class ListeningListResponse(BaseModel):
    items: list[ListeningResponse]
    page: int
    limit: int
    total: int

class ListeningAnswerCreate(BaseModel):
    question_id: str = Field(min_length=1, max_length=100)
    selected_answer: str = Field(min_length=1)