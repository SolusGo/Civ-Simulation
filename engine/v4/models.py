from dataclasses import dataclass, field
import math

@dataclass
class City:
    id: int
    owner: int
    founder: int
    x: int
    y: int
    terrain: str
    quality: float
    capital: bool = False
    population: int = 1
    food: float = 0.
    production: float = 0.
    buildings: set = field(default_factory=set)
    fort: float = 100.
    occupation: int = 0
    destroyed: bool = False
    queue: str = ""
    happiness: float = 0.
    specialists: int = 0
    state: dict = field(default_factory=dict)

@dataclass
class Formation:
    id: int
    owner: int
    city: int
    kind: str
    strength: float
    hp: float = 100.
    xp: float = 0.
    supply: float = 1.
    tier: int = 0
    role: str = ""
    immobilized_until: int = 0
    home_owner: int = -1
    return_turn: int = -1
    promotions: set = field(default_factory=set)
    state: dict = field(default_factory=dict)

    def power(self):
        return self.strength * self.hp/100 * self.supply * (1 + min(.45, self.xp/220)) * (1+.15*self.tier)

@dataclass
class Civ:
    id: int
    profile: dict
    initial_count: int
    gold: float = 150.
    research: float = 0.
    culture: float = 0.
    tourism: float = 0.
    faith: float = 0.
    parts: float = 0.
    army: list = field(default_factory=list)
    cities: list = field(default_factory=list)
    state: dict = field(default_factory=dict)
    votes: int = 0
    alliances: int = 0
    alive: bool = True
    aim: str = ""
    holds: dict = field(default_factory=dict)
    threat: float = 0.
    score: float = 0.
    fatigue: float = 0.

    @property
    def name(self):
        return self.profile["name"]

    @property
    def ability(self):
        return self.profile["ability"]

    @property
    def era(self):
        return min(7, int(self.research / 14))

    def power(self):
        return sum(u.power() for u in self.army)

    def trait(self, name):
        # Compress legacy multipliers: bespoke abilities carry more of the identity.
        return 1 + .15*(self.profile[name]-1)

    def capital(self):
        return next((q for q in self.cities if q.capital and q.founder == self.id),None)
