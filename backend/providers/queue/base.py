from abc import ABC, abstractmethod


class BaseQueueProvider(ABC):

    @abstractmethod
    async def send_message(self, queue_name: str, message: dict) -> bool:
        pass

    @abstractmethod
    async def receive_messages(
        self,
        queue_name: str,
        max_messages: int = 10
    ) -> list[dict]:
        pass

    @abstractmethod
    async def complete_message(self, message_id: str) -> bool:
        pass

    @abstractmethod
    async def dead_letter_message(
        self,
        message_id: str,
        reason: str
    ) -> bool:
        pass
