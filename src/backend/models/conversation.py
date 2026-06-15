from enum import Enum

class SalesStage(Enum):
    GREETING = "greeting"
    DISCOVERY = "discovery"
    VALUE = "value"
    OBJECTION = "objection"
    CLOSING = "closing"
    FOLLOW_UP = "follow_up"

class Conversation:
    def __init__(self, user_id: str):
        self.user_id = user_id
        self.stage = SalesStage.GREETING
        self.data = {
            "need": None,
            "budget": None,
            "urgency": None,
            "user_interest": None
        }

    def advance_stage(self, intent: str):
        """Avanza la fase lógicamente sin acoplar respuestas de texto."""
        if self.stage == SalesStage.GREETING and intent == "buy_intent":
            self.stage = SalesStage.DISCOVERY
        elif self.stage == SalesStage.DISCOVERY:
            self.data["need"] = intent
            self.stage = SalesStage.VALUE
        elif self.stage == SalesStage.VALUE:
            self.stage = SalesStage.OBJECTION
        elif self.stage == SalesStage.OBJECTION:
            if intent == "farewell":
                self.stage = SalesStage.FOLLOW_UP
            elif intent == "buy_intent":
                self.stage = SalesStage.CLOSING
