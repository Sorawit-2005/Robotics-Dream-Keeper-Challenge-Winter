"""Per-frame geometry and short-lived track IDs. No identity or intent inference."""
from dataclasses import dataclass, field

HEAD = ("uncovered", "mask", "glasses", "cap", "hood", "helmet", "balaclava",
        "hand over face", "fabric over face", "head down")
COVER = {"mask", "balaclava", "hand over face", "fabric over face"}
WEAPONS = ("Handgun", "Knife", "Rifle")


@dataclass
class Box:
    name: str
    score: float
    xyxy: tuple
    owner: int = None

    @property
    def cue(self):
        return self.name in COVER or self.name in WEAPONS


@dataclass
class Person:
    id: int
    box: Box
    counts: dict = field(default_factory=dict)
    review: list = field(default_factory=list)


def area(a):
    return max(0, a[2] - a[0]) * max(0, a[3] - a[1])


def overlap(a, b):
    return area((max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])))


def iou(a, b):
    common = overlap(a, b)
    return common / max(1, area(a) + area(b) - common)


def matches(item, person):
    """Require most of the item inside a unique person and head cues near the top."""
    x, y, right, bottom = person.box.xyxy
    l, t, r, b = item.xyxy
    cx, cy = (l+r)/2, (t+b)/2
    if not (x <= cx <= right and y <= cy <= bottom):
        return False
    if item.name in HEAD and cy > y + 0.40 * (bottom - y):
        return False
    return area(item.xyxy) > 0 and overlap(person.box.xyxy, item.xyxy) >= 0.6 * area(item.xyxy)


class Fusion:
    def __init__(self, confirm=2):
        if confirm < 1:
            raise ValueError("confirm must be positive")
        self.confirm = confirm
        self.previous = []
        self.next_id = 1

    def update(self, people, items):
        # Never transfer a warning across a missed frame or ambiguous track match.
        links = [[p for p in self.previous if iou(p.box.xyxy, box.xyxy) >= .35]
                 for box in people]
        current = []
        prior = {}
        for box, candidates in zip(people, links):
            if len(candidates) == 1 and sum(candidates[0] in group for group in links) == 1:
                old = candidates[0]
                prior[old.id] = old.counts
                current.append(Person(old.id, box))
            else:
                current.append(Person(self.next_id, box))
                self.next_id += 1

        for item in items:
            owners = [p for p in current if matches(item, p)]
            item.owner = owners[0].id if len(owners) == 1 else None
            if item.owner is not None and item.cue:
                p = owners[0]
                # Two boxes of the same class in one image still count as one frame.
                p.counts[item.name] = prior.get(p.id, {}).get(item.name, 0) + 1
        for person in current:
            person.review = sorted(k for k, count in person.counts.items() if count >= self.confirm)
        self.previous = current
        return current
