from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator
from .db import LANGUAGES

class Strict(BaseModel):
    model_config=ConfigDict(extra='forbid')

class ProjectOptions(Strict):
    format: Literal['short','long']='short'
    topic_mode: Literal['custom','original','trend']='custom'
    duration: int=Field(default=30,ge=3,le=900)
    count: int=Field(default=1,ge=1,le=10)
    language: str='en'
    voice_language: str='en'
    voice: Literal['none','import_later']='none'
    narrator_speed: float=Field(default=1,ge=0.5,le=2)
    animation_style: Literal['kinetic','storybook','minimal','3d']='kinetic'
    caption_style: Literal['clean','bold','karaoke','none']='clean'
    color_theme: Literal['violet','blue','warm']='violet'
    audience: str=Field(default='General audience',max_length=120)
    music: bool=False
    sound_effects: bool=False
    thumbnail: bool=True
    template: Literal['kinetic-cards']='kinetic-cards'
    resolution: Literal['720p','1080p']='1080p'
    fps: Literal[24,30]=30
    aspect: Literal['9:16','16:9','1:1']='9:16'
    @model_validator(mode='after')
    def valid(self):
        if self.format=='short' and self.duration>180: raise ValueError('Shorts must be at most 180 seconds')
        if self.language not in {l['code'] for l in LANGUAGES} or self.voice_language not in {l['code'] for l in LANGUAGES}: raise ValueError('Unknown language')
        return self

class ProjectCreate(Strict):
    title: str=Field(min_length=1,max_length=160)
    category_id: str=Field(default='6',pattern=r'^(?:[1-9]|1[0-3])$')
    options: ProjectOptions=Field(default_factory=ProjectOptions)
    @model_validator(mode='after')
    def title_valid(self):
        self.title=self.title.strip()
        if not self.title: raise ValueError('Topic cannot be blank')
        return self

class Scene(Strict):
    title: str=Field(min_length=1,max_length=100)
    narration: str=Field(default='',max_length=2000)
    visual: str=Field(default='',max_length=2000)
    caption: str=Field(min_length=1,max_length=180)
    duration: float=Field(gt=0,le=900)

class Character(Strict):
    name: str=Field(min_length=1,max_length=80)
    specification: str=Field(max_length=3000)

class ScriptDocument(Strict):
    schema_version: Literal['1.0']='1.0'
    title: str=Field(min_length=1,max_length=160)
    description: str=Field(default='',max_length=5000)
    thumbnail_concept: str=Field(default='',max_length=2000)
    tags: list[str]=Field(default_factory=list,max_length=20)
    characters: list[Character]=Field(default_factory=list,max_length=20)
    scenes: list[Scene]=Field(min_length=1,max_length=60)

class JobAction(Strict):
    action: Literal['pause','resume','cancel','retry','approve','render_final']

class Preferences(Strict):
    theme: Literal['dark','light']='dark'
