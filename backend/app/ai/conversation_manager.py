from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.conversation import ConversationMessage


@dataclass
class TurnContext:
    history_summary: str
    last_sql: str
    turn_count: int


def build_conversation_context(db: Session, conversation_id: str, max_turns: int = 8) -> TurnContext:
    """Assemble multi-turn conversation history and last generated SQL for follow-up resolution."""
    messages = list(
        db.scalars(
            select(ConversationMessage)
            .where(ConversationMessage.conversation_id == conversation_id)
            .order_by(ConversationMessage.created_at.desc())
            .limit(max_turns)
        ).all()
    )
    messages.reverse()

    lines: list[str] = []
    last_sql = ""
    for msg in messages:
        lines.append(f"{msg.role.upper()}: {msg.content}")
        if msg.generated_sql:
            last_sql = msg.generated_sql
            lines.append(f"SQL: {msg.generated_sql}")

    return TurnContext(
        history_summary="\n".join(lines),
        last_sql=last_sql,
        turn_count=len(messages),
    )


def resolve_followup_question(question: str, context: TurnContext) -> str:
    """Enrich elliptical follow-up questions using prior SQL/conversation context."""
    q = question.strip()
    lowered = q.lower()
    followup_starters = ("and ", "also ", "what about", "how about", "filter ", "only ", "sort ", "group ", "now ")
    if context.last_sql and (lowered.startswith(followup_starters) or len(q.split()) <= 4):
        return f"{q} (follow-up to previous query: {context.last_sql})"
    return q
