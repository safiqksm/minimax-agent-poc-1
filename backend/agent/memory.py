"""
Memory System Implementation

This module implements the Memory System from the architecture diagram.
The Memory System consists of:
1. Short-term Memory - Conversation context, working state
2. Long-term Memory - Vector store, episodic memory, learned patterns

Architecture Reference:
- Memory System box in the diagram
- Short-term and Long-term memory sections
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import json


class ShortTermMemory:
    """
    Short-term Memory for conversation context

    This implements the "Short-term" section of the Memory System.
    It stores:
    - Recent conversation messages
    - Working state
    - Context window
    """

    def __init__(self, max_turns: int = 10, max_tokens: int = 4000):
        """
        Initialize short-term memory

        Args:
            max_turns: Maximum number of conversation turns to keep
            max_tokens: Maximum tokens in context window
        """
        self.max_turns = max_turns
        self.max_tokens = max_tokens
        self.conversation_turns = 0
        self.context_window: List[Dict[str, Any]] = []
        self.working_state: Dict[str, Any] = {}
        self.recent_intents: List[str] = []
        self.created_at = datetime.now().isoformat()

    def add_message(self, role: str, content: str, metadata: Optional[Dict] = None) -> None:
        """
        Add a message to the conversation

        Args:
            role: Message role (user, assistant, system)
            content: Message content
            metadata: Optional metadata
        """
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {}
        }

        self.context_window.append(message)
        self.conversation_turns += 1

        # Trim if exceeds max turns
        if len(self.context_window) > self.max_turns * 2:  # *2 because each turn has user + assistant
            self.context_window = self.context_window[-self.max_turns * 2:]

    def add_intent(self, intent: str) -> None:
        """
        Track detected intents

        Args:
            intent: Detected intent
        """
        self.recent_intents.append(intent)
        if len(self.recent_intents) > 5:
            self.recent_intents = self.recent_intents[-5:]

    def set_working_state(self, key: str, value: Any) -> None:
        """
        Set a value in working state

        Args:
            key: State key
            value: State value
        """
        self.working_state[key] = value

    def get_working_state(self, key: str, default: Any = None) -> Any:
        """
        Get a value from working state

        Args:
            key: State key
            default: Default value if not found

        Returns:
            State value or default
        """
        return self.working_state.get(key, default)

    def clear_working_state(self) -> None:
        """Clear all working state"""
        self.working_state = {}

    def get_context(self, last_n_turns: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Get conversation context

        Args:
            last_n_turns: Optional limit on number of turns

        Returns:
            List of recent messages
        """
        if last_n_turns:
            return self.context_window[-last_n_turns * 2:]
        return self.context_window

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert to dictionary for serialization

        Returns:
            Dictionary representation
        """
        return {
            "conversation_turns": self.conversation_turns,
            "context_window": self.context_window,
            "working_state": self.working_state,
            "recent_intents": self.recent_intents,
            "created_at": self.created_at
        }

    def from_dict(self, data: Dict[str, Any]) -> None:
        """
        Load from dictionary

        Args:
            data: Dictionary data
        """
        self.conversation_turns = data.get("conversation_turns", 0)
        self.context_window = data.get("context_window", [])
        self.working_state = data.get("working_state", {})
        self.recent_intents = data.get("recent_intents", [])
        self.created_at = data.get("created_at", datetime.now().isoformat())


class LongTermMemory:
    """
    Long-term Memory for persistent storage

    This implements the "Long-term" section of the Memory System.
    It stores:
    - Vector embeddings for semantic search
    - Episodic memories
    - Learned patterns and preferences
    """

    def __init__(self):
        """Initialize long-term memory"""
        # In-memory storage (for demo)
        # In production, use ChromaDB or similar vector database
        self.vector_store: List[Dict[str, Any]] = []
        self.episodic_memory: List[Dict[str, Any]] = []
        self.patterns: List[Dict[str, Any]] = []
        self.user_preferences: Dict[str, Any] = {}

    def add_memory(
        self,
        content: str,
        memory_type: str = "general",
        metadata: Optional[Dict] = None
    ) -> str:
        """
        Add a memory to long-term storage

        Args:
            content: Memory content
            memory_type: Type of memory (general, episodic, pattern)
            metadata: Optional metadata

        Returns:
            Memory ID
        """
        memory_id = f"mem_{len(self.vector_store)}_{datetime.now().timestamp()}"

        memory = {
            "id": memory_id,
            "content": content,
            "type": memory_type,
            "metadata": metadata or {},
            "created_at": datetime.now().isoformat(),
            "access_count": 0,
            "last_accessed": datetime.now().isoformat()
        }

        self.vector_store.append(memory)

        if memory_type == "episodic":
            self.episodic_memory.append(memory)

        return memory_id

    def retrieve_memories(
        self,
        query: str,
        top_k: int = 5,
        memory_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant memories using simple keyword matching

        In production, use vector similarity search with embeddings.

        Args:
            query: Search query
            top_k: Number of memories to retrieve
            memory_type: Optional filter by memory type

        Returns:
            List of relevant memories
        """
        query_lower = query.lower()
        query_words = set(query_lower.split())

        scored_memories = []

        for memory in self.vector_store:
            # Filter by type if specified
            if memory_type and memory["type"] != memory_type:
                continue

            # Simple keyword scoring
            content_lower = memory["content"].lower()
            content_words = set(content_lower.split())

            # Calculate relevance score
            intersection = query_words & content_words
            if intersection:
                score = len(intersection) / len(query_words)
                scored_memories.append((score, memory))

        # Sort by score descending
        scored_memories.sort(key=lambda x: x[0], reverse=True)

        # Update access count
        results = []
        for score, memory in scored_memories[:top_k]:
            memory["access_count"] += 1
            memory["last_accessed"] = datetime.now().isoformat()
            memory["relevance_score"] = score
            results.append(memory)

        return results

    def add_episode(
        self,
        event_type: str,
        content: str,
        outcome: str,
        metadata: Optional[Dict] = None
    ) -> str:
        """
        Add an episodic memory (specific event/episode)

        Args:
            event_type: Type of event
            content: Event description
            outcome: Outcome of the event
            metadata: Optional metadata

        Returns:
            Episode ID
        """
        episode = {
            "id": f"ep_{len(self.episodic_memory)}_{datetime.now().timestamp()}",
            "event_type": event_type,
            "content": content,
            "outcome": outcome,
            "metadata": metadata or {},
            "created_at": datetime.now().isoformat()
        }

        self.episodic_memory.append(episode)

        # Also add to general vector store
        self.add_memory(
            content=f"{event_type}: {content} -> {outcome}",
            memory_type="episodic",
            metadata=episode
        )

        return episode["id"]

    def add_pattern(
        self,
        pattern_type: str,
        pattern: str,
        description: str,
        examples: Optional[List[str]] = None
    ) -> str:
        """
        Add a learned pattern

        Args:
            pattern_type: Type of pattern
            pattern: Pattern string/regex
            description: Pattern description
            examples: Example matches

        Returns:
            Pattern ID
        """
        pattern_obj = {
            "id": f"pat_{len(self.patterns)}_{datetime.now().timestamp()}",
            "type": pattern_type,
            "pattern": pattern,
            "description": description,
            "examples": examples or [],
            "created_at": datetime.now().isoformat()
        }

        self.patterns.append(pattern_obj)
        return pattern_obj["id"]

    def set_preference(self, key: str, value: Any) -> None:
        """
        Set a user preference

        Args:
            key: Preference key
            value: Preference value
        """
        self.user_preferences[key] = value

    def get_preference(self, key: str, default: Any = None) -> Any:
        """
        Get a user preference

        Args:
            key: Preference key
            default: Default value if not found

        Returns:
            Preference value or default
        """
        return self.user_preferences.get(key, default)

    def get_all_preferences(self) -> Dict[str, Any]:
        """
        Get all user preferences

        Returns:
            All preferences
        """
        return self.user_preferences.copy()

    def get_episodes(
        self,
        event_type: Optional[str] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Get episodic memories

        Args:
            event_type: Optional filter by event type
            limit: Maximum number of episodes

        Returns:
            List of episodes
        """
        episodes = self.episodic_memory

        if event_type:
            episodes = [e for e in episodes if e.get("event_type") == event_type]

        return episodes[-limit:]

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert to dictionary for serialization

        Returns:
            Dictionary representation
        """
        return {
            "vector_store": self.vector_store,
            "episodic_memory": self.episodic_memory,
            "patterns": self.patterns,
            "user_preferences": self.user_preferences
        }

    def from_dict(self, data: Dict[str, Any]) -> None:
        """
        Load from dictionary

        Args:
            data: Dictionary data
        """
        self.vector_store = data.get("vector_store", [])
        self.episodic_memory = data.get("episodic_memory", [])
        self.patterns = data.get("patterns", [])
        self.user_preferences = data.get("user_preferences", {})


class MemoryManager:
    """
    Memory Manager - Coordinates Short-term and Long-term Memory

    This class manages both memory systems and handles the bidirectional
    flow shown in the architecture diagram.

    Architecture Reference:
    - Memory System box in diagram
    - Arrows showing data flow between Reasoning Engine and Memory
    """

    def __init__(self):
        """Initialize memory manager"""
        self.short_term = ShortTermMemory()
        self.long_term = LongTermMemory()
        self.session_id: Optional[str] = None

    def initialize_session(self, session_id: str, user_id: str) -> None:
        """
        Initialize a new session

        Args:
            session_id: Unique session identifier
            user_id: User identifier
        """
        self.session_id = session_id
        self.short_term = ShortTermMemory()
        self.long_term = LongTermMemory()

        # Add session start to episodic memory
        self.long_term.add_episode(
            event_type="session_start",
            content=f"New session started for user {user_id}",
            outcome="Session initialized"
        )

    def add_user_message(self, content: str) -> None:
        """
        Add a user message to memory

        Args:
            content: Message content
        """
        self.short_term.add_message("user", content)

    def add_assistant_message(self, content: str, metadata: Optional[Dict] = None) -> None:
        """
        Add an assistant message to memory

        Args:
            content: Message content
            metadata: Optional metadata
        """
        self.short_term.add_message("assistant", content, metadata)

    def retrieve_context(self, query: str, include_long_term: bool = True) -> Dict[str, Any]:
        """
        Retrieve relevant context from both memory systems

        This function is called by the Reasoning Engine to get context.

        Args:
            query: Query for retrieving long-term memories
            include_long_term: Whether to include long-term memories

        Returns:
            Dictionary with short-term and long-term context
        """
        context = {
            "short_term": self.short_term.to_dict(),
            "long_term": [] if include_long_term else []
        }

        if include_long_term:
            # Retrieve relevant long-term memories
            relevant_memories = self.long_term.retrieve_memories(query, top_k=5)
            context["long_term"] = relevant_memories

        return context

    def consolidate_to_long_term(
        self,
        important_info: str,
        memory_type: str = "general"
    ) -> str:
        """
        Consolidate important information to long-term memory

        This is called after successful task completion.

        Args:
            important_info: Information to store
            memory_type: Type of memory

        Returns:
            Memory ID
        """
        return self.long_term.add_memory(important_info, memory_type)

    def get_conversation_history(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Get conversation history

        Args:
            limit: Optional limit on number of messages

        Returns:
            List of conversation messages
        """
        history = self.short_term.get_context()
        if limit:
            history = history[-limit:]
        return history

    def export_state(self) -> Dict[str, Any]:
        """
        Export complete memory state for persistence

        Returns:
            Dictionary with all memory data
        """
        return {
            "session_id": self.session_id,
            "short_term": self.short_term.to_dict(),
            "long_term": self.long_term.to_dict(),
            "exported_at": datetime.now().isoformat()
        }

    def import_state(self, state: Dict[str, Any]) -> None:
        """
        Import memory state from persistence

        Args:
            state: Previously exported state
        """
        self.session_id = state.get("session_id")

        if "short_term" in state:
            self.short_term.from_dict(state["short_term"])

        if "long_term" in state:
            self.long_term.from_dict(state["long_term"])


# Singleton instance for easy access
memory_manager = MemoryManager()
