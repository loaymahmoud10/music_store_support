from typing import TypedDict, List, Optional, Dict
from langchain_core.messages import BaseMessage

class State(TypedDict):
    """Shared state passed between supervisor and sub-agents."""
    messages: List[BaseMessage]            # Conversation history
    customer_id: Optional[int]             # Verified customer ID (None if not yet verified)
    preferences: Optional[Dict[str, str]]  # Long-term or session preferences
