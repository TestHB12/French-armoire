"""API router for vocabulary and progress endpoints."""

from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Field, select
from sqlmodel.ext.asyncio.session import AsyncSession

from db import get_session_maker
from db.models.vocabulary import Vocabulary
from db.models.progress import Progress

router = APIRouter()


# Request/Response models

class VocabularyResponse(BaseModel):
    id: int
    french: str
    german: str
    article: str
    compartment_id: str
    compartment_type: str
    category: str


class CompartmentResponse(BaseModel):
    compartment_id: str
    compartment_type: str
    vocabulary: list[VocabularyResponse]


class CheckAnswerRequest(BaseModel):
    compartment_id: str
    answer: str
    user_id: str = "default_user"


class CheckAnswerResponse(BaseModel):
    correct: bool
    correct_answer: str | None = None
    compartment_opens: bool
    message: str


class ProgressResponse(BaseModel):
    vocabulary_id: int
    french: str
    german: str
    learned: bool
    attempts: int
    correct_attempts: int


class UserProgressResponse(BaseModel):
    total_words: int
    learned_words: int
    progress_percentage: float
    words: list[ProgressResponse]


# Dependency for database session
async def get_session() -> AsyncSession:
    async with get_session_maker()() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]


@router.get("/vocabulary", response_model=list[VocabularyResponse])
async def list_vocabulary(session: SessionDep) -> list[VocabularyResponse]:
    """List all vocabulary words."""
    result = await session.execute(select(Vocabulary))
    vocabularies = result.scalars().all()
    return [
        VocabularyResponse(
            id=v.id,
            french=v.french,
            german=v.german,
            article=v.article,
            compartment_id=v.compartment_id,
            compartment_type=v.compartment_type,
            category=v.category,
        )
        for v in vocabularies
    ]


@router.get("/vocabulary/compartments", response_model=list[CompartmentResponse])
async def list_compartments(session: SessionDep) -> list[CompartmentResponse]:
    """List vocabulary grouped by cabinet compartments."""
    result = await session.execute(select(Vocabulary))
    vocabularies = result.scalars().all()
    
    compartments: dict[str, CompartmentResponse] = {}
    for v in vocabularies:
        if v.compartment_id not in compartments:
            compartments[v.compartment_id] = CompartmentResponse(
                compartment_id=v.compartment_id,
                compartment_type=v.compartment_type,
                vocabulary=[],
            )
        compartments[v.compartment_id].vocabulary.append(
            VocabularyResponse(
                id=v.id,
                french=v.french,
                german=v.german,
                article=v.article,
                compartment_id=v.compartment_id,
                compartment_type=v.compartment_type,
                category=v.category,
            )
        )
    
    return list(compartments.values())


@router.post("/vocabulary/check", response_model=CheckAnswerResponse)
async def check_answer(request: CheckAnswerRequest, session: SessionDep) -> CheckAnswerResponse:
    """Check if the user's answer matches the vocabulary in the given compartment."""
    # Find vocabulary in the compartment
    result = await session.execute(
        select(Vocabulary).where(Vocabulary.compartment_id == request.compartment_id)
    )
    vocabulary = result.scalars().first()
    
    if not vocabulary:
        raise HTTPException(status_code=404, detail="Compartment not found or empty")
    
    # Normalize answers for comparison (case-insensitive, ignore articles)
    answer_normalized = request.answer.lower().strip()
    correct_normalized = vocabulary.french.lower().strip()
    
    # Also check without article
    answer_without_article = answer_normalized.replace("le ", "").replace("la ", "").replace("les ", "").strip()
    correct_without_article = correct_normalized.replace("le ", "").replace("la ", "").replace("les ", "").strip()
    
    is_correct = (
        answer_normalized == correct_normalized or
        answer_without_article == correct_without_article
    )
    
    # Update or create progress record
    progress_result = await session.execute(
        select(Progress).where(
            Progress.user_id == request.user_id,
            Progress.vocabulary_id == vocabulary.id
        )
    )
    progress = progress_result.scalars().first()
    
    now = datetime.now(timezone.utc).isoformat()
    
    if not progress:
        progress = Progress(
            user_id=request.user_id,
            vocabulary_id=vocabulary.id,
            learned=is_correct,
            attempts=1,
            correct_attempts=1 if is_correct else 0,
            last_attempt_at=now,
        )
        session.add(progress)
    else:
        progress.attempts += 1
        if is_correct:
            progress.correct_attempts += 1
            progress.learned = True
        progress.last_attempt_at = now
    
    await session.commit()
    
    if is_correct:
        return CheckAnswerResponse(
            correct=True,
            compartment_opens=True,
            message=f"Richtig! {vocabulary.article} {vocabulary.french.split(' ', 1)[-1] if ' ' in vocabulary.french else vocabulary.french} bedeutet '{vocabulary.german}'",
        )
    else:
        return CheckAnswerResponse(
            correct=False,
            correct_answer=vocabulary.french,
            compartment_opens=False,
            message=f"Nicht ganz. Das richtige Wort ist '{vocabulary.french}' ({vocabulary.german})",
        )


@router.get("/progress/{user_id}", response_model=UserProgressResponse)
async def get_user_progress(user_id: str, session: SessionDep) -> UserProgressResponse:
    """Get a user's learning progress."""
    # Get all vocabulary
    vocab_result = await session.execute(select(Vocabulary))
    all_vocabulary = vocab_result.scalars().all()
    
    # Get user progress
    progress_result = await session.execute(
        select(Progress).where(Progress.user_id == user_id)
    )
    user_progress = {p.vocabulary_id: p for p in progress_result.scalars().all()}
    
    words = []
    learned_count = 0
    
    for v in all_vocabulary:
        progress = user_progress.get(v.id)
        learned = progress.learned if progress else False
        attempts = progress.attempts if progress else 0
        correct_attempts = progress.correct_attempts if progress else 0
        
        if learned:
            learned_count += 1
        
        words.append(ProgressResponse(
            vocabulary_id=v.id,
            french=v.french,
            german=v.german,
            learned=learned,
            attempts=attempts,
            correct_attempts=correct_attempts,
        ))
    
    total = len(all_vocabulary)
    percentage = (learned_count / total * 100) if total > 0 else 0
    
    return UserProgressResponse(
        total_words=total,
        learned_words=learned_count,
        progress_percentage=round(percentage, 1),
        words=words,
    )


@router.post("/vocabulary/seed")
async def seed_vocabulary(session: SessionDep) -> dict:
    """Seed the database with initial living room vocabulary."""
    # Check if vocabulary already exists
    result = await session.execute(select(Vocabulary).limit(1))
    existing = result.scalars().first()
    
    if existing:
        return {"message": "Vocabulary already seeded", "count": 0}
    
    now = datetime.now(timezone.utc).isoformat()
    
    vocabulary_data = [
        # Doors (Türen)
        {"french": "le canapé", "german": "das Sofa", "article": "le", "compartment_id": "door_1", "compartment_type": "door"},
        {"french": "le fauteuil", "german": "der Sessel", "article": "le", "compartment_id": "door_2", "compartment_type": "door"},
        {"french": "la télévision", "german": "der Fernseher", "article": "la", "compartment_id": "door_3", "compartment_type": "door"},
        {"french": "la lampe", "german": "die Lampe", "article": "la", "compartment_id": "door_4", "compartment_type": "door"},
        
        # Drawers (Schubladen)
        {"french": "le livre", "german": "das Buch", "article": "le", "compartment_id": "drawer_1", "compartment_type": "drawer"},
        {"french": "la télécommande", "german": "die Fernbedienung", "article": "la", "compartment_id": "drawer_2", "compartment_type": "drawer"},
        {"french": "le coussin", "german": "das Kissen", "article": "le", "compartment_id": "drawer_3", "compartment_type": "drawer"},
        {"french": "le tapis", "german": "der Teppich", "article": "le", "compartment_id": "drawer_4", "compartment_type": "drawer"},
        {"french": "la plante", "german": "die Pflanze", "article": "la", "compartment_id": "drawer_5", "compartment_type": "drawer"},
        {"french": "le vase", "german": "die Vase", "article": "le", "compartment_id": "drawer_6", "compartment_type": "drawer"},
    ]
    
    for item in vocabulary_data:
        vocab = Vocabulary(
            french=item["french"],
            german=item["german"],
            article=item["article"],
            compartment_id=item["compartment_id"],
            compartment_type=item["compartment_type"],
            category="living_room",
            created_at=now,
        )
        session.add(vocab)
    
    await session.commit()
    
    return {"message": "Vocabulary seeded successfully", "count": len(vocabulary_data)}
