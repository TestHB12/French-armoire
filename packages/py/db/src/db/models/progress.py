"""User progress model for tracking learned vocabulary."""

from sqlmodel import Field, SQLModel


class Progress(SQLModel, table=True):
    """Tracks which vocabulary words a user has learned."""

    __tablename__ = "progress"

    id: int | None = Field(default=None, primary_key=True)
    user_id: str = Field(index=True, description="User identifier")
    vocabulary_id: int = Field(foreign_key="vocabulary.id", index=True, description="Reference to vocabulary")
    learned: bool = Field(default=False, description="Whether the word has been learned")
    attempts: int = Field(default=0, description="Number of attempts")
    correct_attempts: int = Field(default=0, description="Number of correct attempts")
    last_attempt_at: str | None = Field(default=None, description="ISO timestamp of last attempt")
