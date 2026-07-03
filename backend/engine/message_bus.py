"""
Corenexus AI — Message Bus

In-memory pub/sub system for inter-agent communication.
Enables agents to send messages, subscribe to topics, and receive notifications
without tight coupling between agents.

Design: Observer + Pub/Sub pattern.
The MessageBus decouples agents — they don't need to know about each other.
"""

import asyncio
import logging
from typing import Any, Callable, Dict, List, Optional, Awaitable

logger = logging.getLogger(__name__)

# Type alias for subscriber callbacks
SubscriberCallback = Callable[[str, Dict[str, Any]], Awaitable[None]]


class MessageBus:
    """
    Asynchronous in-memory message bus for agent communication.

    Features:
    - Topic-based pub/sub (agents subscribe to specific topics)
    - Message history for debugging
    - Wildcard subscriptions
    - Async delivery with fire-and-forget option

    Usage:
        bus = MessageBus()

        # Subscribe
        await bus.subscribe("research.done", my_callback)

        # Publish
        await bus.publish("research.done", {"data": "..."})
    """

    def __init__(self):
        self._subscribers: Dict[str, List[SubscriberCallback]] = {}
        self._history: List[Dict[str, Any]] = []
        self._max_history = 1000
        self._lock = asyncio.Lock()

    async def subscribe(self, topic: str, callback: SubscriberCallback):
        """
        Subscribe to a topic.

        Topics can use wildcards:
        - "agent.*" — receives all agent events
        - "agent.research.*" — receives all research agent events
        - "agent.research.done" — receives only research completion events
        """
        async with self._lock:
            if topic not in self._subscribers:
                self._subscribers[topic] = []
            self._subscribers[topic].append(callback)
            logger.debug(f"Subscribed to topic: {topic}")

    async def unsubscribe(self, topic: str, callback: SubscriberCallback):
        """Remove a subscriber from a topic."""
        async with self._lock:
            if topic in self._subscribers:
                self._subscribers[topic] = [
                    cb for cb in self._subscribers[topic] if cb != callback
                ]

    async def publish(self, topic: str, data: Dict[str, Any] = None):
        """
        Publish a message to a topic.

        Delivers to all matching subscribers, including wildcard matches.
        """
        data = data or {}
        message = {"topic": topic, "data": data}

        # Store in history
        await self._add_to_history(message)

        # Find matching subscribers
        matching_callbacks = []
        async with self._lock:
            for sub_topic, callbacks in self._subscribers.items():
                if self._topic_matches(sub_topic, topic):
                    matching_callbacks.extend(callbacks)

        # Deliver to all matching subscribers (fire-and-forget)
        if matching_callbacks:
            logger.debug(f"Publishing to '{topic}': {len(matching_callbacks)} subscribers")
            tasks = [self._safe_deliver(cb, topic, data) for cb in matching_callbacks]
            await asyncio.gather(*tasks, return_exceptions=True)
        else:
            logger.debug(f"No subscribers for topic: {topic}")

    async def _safe_deliver(self, callback: SubscriberCallback, topic: str, data: Dict[str, Any]):
        """Safely deliver a message, catching any errors."""
        try:
            await callback(topic, data)
        except Exception as e:
            logger.error(f"Error delivering to subscriber for '{topic}': {e}")

    def _topic_matches(self, subscription: str, published: str) -> bool:
        """
        Check if a subscription topic matches a published topic (with wildcard support).

        Matching rules:
        - Exact match: "agent.research.done" matches "agent.research.done"
        - Single-level wildcard: "agent.*" matches "agent.research" (one segment only)
        - Multi-level trailing wildcard: "agent.**" matches "agent.research.done.sub"
        """
        if subscription == published:
            return True
        if "*" not in subscription and "**" not in subscription:
            return False

        sub_parts = subscription.split(".")
        pub_parts = published.split(".")

        # Multi-level trailing wildcard: "prefix.**" matches "prefix.anything.here"
        if sub_parts[-1] == "**":
            prefix = sub_parts[:-1]
            if len(pub_parts) < len(prefix):
                return False
            return all(s == p for s, p in zip(prefix, pub_parts))

        # Single-level wildcard: each "*" matches exactly one segment
        if len(sub_parts) != len(pub_parts):
            return False

        return all(s == p or s == "*" for s, p in zip(sub_parts, pub_parts))

    async def _add_to_history(self, message: Dict[str, Any]):
        """Add message to history buffer."""
        async with self._lock:
            self._history.append(message)
            if len(self._history) > self._max_history:
                self._history = self._history[-self._max_history:]

    def get_history(self, topic: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get message history, optionally filtered by topic."""
        if topic:
            return [m for m in self._history if m["topic"] == topic]
        return list(self._history)

    def clear_history(self):
        """Clear message history."""
        self._history.clear()

    @property
    def subscriber_count(self) -> int:
        """Total number of active subscriptions."""
        return sum(len(cbs) for cbs in self._subscribers.values())

    @property
    def topics(self) -> List[str]:
        """List of all active subscription topics."""
        return list(self._subscribers.keys())


# Singleton instance
message_bus = MessageBus()
