from pydantic import BaseModel, ConfigDict, Field


class Product(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    brand: str
    price: float = Field(ge=0)
    currency: str = "CNY"
    vram_gb: int = Field(ge=1)
    image_url: str
    description: str
    specs: dict[str, int | str | float] = Field(default_factory=dict)
