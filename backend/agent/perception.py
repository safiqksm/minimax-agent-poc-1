"""
Perception Layer Implementation

This module implements the Perception Layer from the architecture diagram.
The Perception Layer is responsible for:
1. Processing raw user input
2. Extracting intent and entities
3. Understanding context

Architecture Reference:
- Input → Perception Layer (in diagram)
- "Perceive" function inside the Perception Layer box
"""

from typing import Dict, Any, List, Optional
import re
from datetime import datetime


class PerceptionLayer:
    """
    Perception Layer for processing and understanding user input

    This class implements the Perception Layer shown in the diagram.
    It takes raw input and processes it to extract meaningful information.

    Components:
        - Input parsing
        - Intent detection
        - Entity extraction
        - Context understanding
    """

    def __init__(self):
        """Initialize the Perception Layer"""
        self.intent_patterns = {
            "greeting": [
                r"\b(hi|hello|hey|greetings)\b",
                r"\b(good morning|good afternoon|good evening)\b"
            ],
            "question": [
                r"\b(what|who|where|when|why|how)\b",
                r"\b(can you|could you|tell me|explain)\b"
            ],
            "task_request": [
                r"\b(please|can you|could you|would you)\b.*\b(do|create|make|generate|find|search)\b",
                r"\b(i need|i want|i'd like)\b"
            ],
            "information_provided": [
                r"\b(the|a|an)\b.*\b(is|are|was|were)\b",
                r"\b(here is|here's|here's)\b"
            ],
            "confirmation": [
                r"\b(yes|yeah|yep|correct|right|exactly)\b",
                r"\b(that's correct|that is right)\b"
            ],
            "negation": [
                r"\b(no|nope|nah|not|cancel|stop)\b",
                r"\b(i don't|i do not|i'm not)\b"
            ]
        }

        # Entity patterns for common types
        self.entity_patterns = {
            "email": r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            "url": r'https?://[^\s]+',
            "date": r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b',
            "time": r'\b\d{1,2}:\d{2}(?::\d{2})?(?:\s*(?:AM|PM|am|pm))?\b',
            "number": r'\b\d+(?:,\d{3})*(?:\.\d+)?\b',
            "code": r'`[^`]+`',
            "hashtag": r'#\w+',
            "mention": r'@\w+'
        }

    def perceive(self, raw_input: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Main perception function - Process raw input

        This is the main entry point for the Perception Layer as shown in the diagram.
        It orchestrates all perception sub-functions.

        Args:
            raw_input: Raw user input string
            context: Optional context from previous interactions

        Returns:
            Dictionary containing:
                - parsed: Boolean indicating successful parsing
                - intent: Detected user intent
                - entities: Extracted entities
                - sentiment: Detected sentiment
                - cleaned_input: Cleaned/processed input
                - confidence: Confidence score for the parsing
        """
        result = {
            "raw_input": raw_input,
            "parsed": True,
            "intent": None,
            "entities": [],
            "sentiment": "neutral",
            "cleaned_input": raw_input,
            "confidence": 0.0,
            "timestamp": datetime.now().isoformat()
        }

        # Step 1: Clean the input
        result["cleaned_input"] = self._clean_input(raw_input)

        # Step 2: Detect intent
        result["intent"] = self._detect_intent(result["cleaned_input"])

        # Step 3: Extract entities
        result["entities"] = self._extract_entities(result["cleaned_input"])

        # Step 4: Analyze sentiment
        result["sentiment"] = self._analyze_sentiment(result["cleaned_input"])

        # Step 5: Calculate confidence
        result["confidence"] = self._calculate_confidence(result)

        return result

    def _clean_input(self, raw_input: str) -> str:
        """
        Clean and normalize input text

        This function prepares the raw input for processing by:
        - Removing extra whitespace
        - Normalizing unicode characters
        - Handling special characters

        Args:
            raw_input: Raw input string

        Returns:
            Cleaned input string
        """
        # Remove extra whitespace
        cleaned = re.sub(r'\s+', ' ', raw_input)

        # Strip leading/trailing whitespace
        cleaned = cleaned.strip()

        # Normalize quotes
        cleaned = cleaned.replace('"', '"').replace('"', '"')
        cleaned = cleaned.replace(''', "'").replace(''', "'")

        return cleaned

    def _detect_intent(self, cleaned_input: str) -> Dict[str, Any]:
        """
        Detect user intent from input

        This function analyzes the input to determine what the user wants to do.
        It matches against predefined intent patterns.

        Args:
            cleaned_input: Cleaned input string

        Returns:
            Dictionary with detected intent and confidence
        """
        intent_results = {}

        # Check each intent pattern
        for intent_name, patterns in self.intent_patterns.items():
            matches = 0
            for pattern in patterns:
                if re.search(pattern, cleaned_input, re.IGNORECASE):
                    matches += 1

            if matches > 0:
                # Calculate confidence based on pattern matches
                confidence = min(matches / len(patterns), 1.0)
                intent_results[intent_name] = confidence

        # Determine primary intent
        if intent_results:
            primary_intent = max(intent_results, key=intent_results.get)
            primary_confidence = intent_results[primary_intent]
        else:
            # Default to question if no pattern matches
            primary_intent = "question"
            primary_confidence = 0.5

        return {
            "primary": primary_intent,
            "all_intents": intent_results,
            "confidence": primary_confidence
        }

    def _extract_entities(self, cleaned_input: str) -> List[Dict[str, Any]]:
        """
        Extract entities from input

        This function identifies and extracts specific entities from the input:
        - Email addresses
        - URLs
        - Dates and times
        - Numbers
        - Code snippets
        - And more

        Args:
            cleaned_input: Cleaned input string

        Returns:
            List of extracted entities with type and value
        """
        entities = []

        for entity_type, pattern in self.entity_patterns.items():
            matches = re.findall(pattern, cleaned_input)
            for match in matches:
                entities.append({
                    "type": entity_type,
                    "value": match,
                    "start_index": cleaned_input.find(match),
                    "end_index": cleaned_input.find(match) + len(match)
                })

        return entities

    def _analyze_sentiment(self, cleaned_input: str) -> str:
        """
        Analyze sentiment of input

        This is a simple sentiment analysis based on keyword matching.
        For production, consider using Azure Text Analytics or other NLP services.

        Args:
            cleaned_input: Cleaned input string

        Returns:
            Sentiment label: "positive", "negative", or "neutral"
        """
        positive_words = [
            "great", "excellent", "amazing", "wonderful", "fantastic",
            "good", "nice", "love", "like", "happy", "pleased",
            "thank", "thanks", "appreciate", "helpful"
        ]

        negative_words = [
            "bad", "terrible", "awful", "horrible", "hate",
            "dislike", "sad", "angry", "frustrated", "annoyed",
            "problem", "issue", "error", "wrong", "fail"
        ]

        input_lower = cleaned_input.lower()
        positive_count = sum(1 for word in positive_words if word in input_lower)
        negative_count = sum(1 for word in negative_words if word in input_lower)

        if positive_count > negative_count:
            return "positive"
        elif negative_count > positive_count:
            return "negative"
        else:
            return "neutral"

    def _calculate_confidence(self, perception_result: Dict[str, Any]) -> float:
        """
        Calculate overall confidence in the perception

        This function combines various confidence metrics to produce
        an overall confidence score.

        Args:
            perception_result: Result from perception

        Returns:
            Confidence score between 0 and 1
        """
        # Weight factors for different components
        intent_confidence = perception_result["intent"].get("confidence", 0.5) * 0.5
        entity_confidence = min(len(perception_result["entities"]) * 0.1, 0.3)
        length_confidence = min(len(perception_result["cleaned_input"]) / 100, 0.2)

        total_confidence = intent_confidence + entity_confidence + length_confidence
        return min(total_confidence, 1.0)

    def process_with_context(
        self,
        raw_input: str,
        short_term_memory: Dict[str, Any],
        long_term_memory: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Process input with context from memory

        This function combines the current input with context from
        the Memory System (both short-term and long-term).

        Args:
            raw_input: Raw user input
            short_term_memory: Recent conversation context
            long_term_memory: Retrieved long-term memories

        Returns:
            Enhanced perception result with context
        """
        # Base perception
        perception = self.perceive(raw_input)

        # Add context from short-term memory
        if short_term_memory:
            perception["context"] = {
                "recent_intents": short_term_memory.get("recent_intents", []),
                "conversation_turns": short_term_memory.get("conversation_turns", 0),
                "working_state": short_term_memory.get("working_state", {})
            }

        # Add relevant memories from long-term memory
        if long_term_memory:
            perception["relevant_memories"] = long_term_memory

        return perception


# Singleton instance for easy access
perception_layer = PerceptionLayer()
