"""Vocabulary model for French learning words."""

from sqlmodel import Field, SQLModel


class Vocabulary(SQLModel, table=True):
    """A French vocabulary word with its German translation and cabinet compartment."""

    __tablename__ = "vocabulary"

    id: int | None = Field(default=None, primary_key=True)
    french: str = Field(index=True, description="The French word (e.g. 'le canapé')")
    german: str = Field(index=True, description="The German translation (e.g. 'das Sofa')")
    article: str = Field(description="The French article (le, la, les, etc.)")
    compartment_id: str = Field(index=True, description="Cabinet compartment identifier (e.g. 'door_1', 'drawer_2')")
    compartment_type: str = Field(description="Either 'door' or 'drawer'")
    category: str = Field(default="living_room", description="Vocabulary category")
    created_at: str = Field(description="ISO timestamp of creation")
