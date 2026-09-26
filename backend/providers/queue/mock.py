import asyncio
import logging
from uuid import uuid4

logger = logging.getLogger(__name__)


class MockQueueProvider:
    def __init__(self):
        self.queues: dict[str, asyncio.Queue] = {}
        self.dead_letter_queue: list[dict] = []

    def _ensure_queue(self, queue_name: str) -> asyncio.Queue:
        if queue_name not in self.queues:
            self.queues[queue_name] = asyncio.Queue()
        return self.queues[queue_name]

    async def send_message(self, queue_name: str, message: dict) -> bool:
        queue = self._ensure_queue(queue_name)
        message_id = str(uuid4())
        await queue.put({
            "id": message_id,
            "body": message,
            "delivery_count": 0,
        })
        logger.info(f"Sent message {message_id} to queue {queue_name}")
        return True

    async def receive_messages(
        self,
        queue_name: str,
        max_messages: int = 10
    ) -> list[dict]:
        queue = self._ensure_queue(queue_name)
        messages = []
        try:
            for _ in range(max_messages):
                message = queue.get_nowait()
                message["delivery_count"] += 1
                messages.append(message)
        except asyncio.QueueEmpty:
            pass
        logger.debug(f"Received {len(messages)} messages from {queue_name}")
        return messages

    async def complete_message(self, message_id: str) -> bool:
        logger.info(f"Completed message {message_id}")
        return True

    async def dead_letter_message(
        self,
        message_id: str,
        reason: str
    ) -> bool:
        self.dead_letter_queue.append({
            "message_id": message_id,
            "reason": reason,
        })
        logger.warning(f"Dead-lettered message {message_id}: {reason}")
        return True
