"""Count questions, so the free allowance is never passed. Pasted answers are not counted."""

import json
import threading
import time

from sifarish import storage

from . import settings

DAY = 24 * 60 * 60


class Limits:
    """The daily count is kept in a file, so a restart does not reset it. The file holds only
    times. Visitors are counted in memory and forgotten when the server stops. A free host
    also throws the file away when it sleeps; then Groq's own limit is what stops us."""

    def __init__(self, path=settings.USAGE_PATH, clock=time.time):
        self.path, self.clock = path, clock
        self.visitors = {}
        self.lock = threading.Lock()

    def _recent(self, times):
        return [t for t in times if self.clock() - t < DAY]

    def _today(self):
        return self._recent(r["time"] for r in storage.load_answers(self.path)[0])

    def left_today(self):
        with self.lock:
            return max(0, settings.QUESTIONS_PER_DAY - len(self._today()))

    def take(self, visitor):
        """Use one question. Returns None, or which limit is reached: "day" or "visitor"."""
        with self.lock:
            # Forget visitors whose questions are older than a day.
            self.visitors = {v: self._recent(t) for v, t in self.visitors.items() if self._recent(t)}
            today, mine = self._today(), self.visitors.get(visitor, [])
            if len(today) >= settings.QUESTIONS_PER_DAY:
                return "day"
            if len(mine) >= settings.QUESTIONS_PER_VISITOR:
                return "visitor"
            now = self.clock()
            self.path.write_text("".join(json.dumps({"time": t}) + "\n" for t in [*today, now]),
                                 encoding="utf-8", newline="\n")
            self.visitors[visitor] = [*mine, now]
            return None

    def give_back(self, visitor):
        """No answer arrived. The visitor gets the question back; the day's count stays,
        because the requests were sent."""
        with self.lock:
            if self.visitors.get(visitor):
                self.visitors[visitor].pop()
