import logging
import json
from azure.servicebus import ServiceBusClient
from azure.core.exceptions import AzureError
from providers.queue.base import BaseQueueProvider
from config.settings import settings

logger = logging.getLogger(__name__)


class AzureServiceBusProvider(BaseQueueProvider):
    """Azure Service Bus Queue Provider"""

    def __init__(self):
        self.connection_string = settings.azure_service_bus_connection_string
        self.queue_name = settings.azure_service_bus_queue_name

        if not self.connection_string:
            raise ValueError("AZURE_SERVICE_BUS_CONNECTION_STRING not configured")
        if not self.queue_name:
            raise ValueError("AZURE_SERVICE_BUS_QUEUE_NAME not configured")

        logger.info(f"Azure Service Bus Provider initialized. Queue: {self.queue_name}")

    async def send_message(self, queue_name: str, message: dict) -> bool:
        """Send message to Azure Service Bus queue"""
        try:
            client = ServiceBusClient.from_connection_string(self.connection_string)

            with client:
                sender = client.get_queue_sender(queue_name=queue_name)
                message_body = json.dumps(message)

                with sender:
                    from azure.servicebus import ServiceBusMessage
                    sb_message = ServiceBusMessage(message_body)
                    sender.send_messages(sb_message)

            ticket_id = message.get('ticket_id', 'unknown')
            logger.info(f"Message sent to Service Bus queue '{queue_name}': ticket_id={ticket_id}")
            return True

        except AzureError as e:
            ticket_id = message.get('ticket_id', 'unknown')
            logger.error(f"Azure Service Bus error sending message for ticket {ticket_id}: {str(e)}")
            return False
        except Exception as e:
            ticket_id = message.get('ticket_id', 'unknown')
            logger.error(f"Error sending message to Service Bus for ticket {ticket_id}: {str(e)}")
            return False

    async def receive_messages(
        self,
        queue_name: str,
        max_messages: int = 10,
        max_wait_time: int = 5
    ) -> list[dict]:
        """Receive messages from Azure Service Bus queue"""
        try:
            client = ServiceBusClient.from_connection_string(self.connection_string)
            messages = []

            with client:
                receiver = client.get_queue_receiver(queue_name=queue_name)

                with receiver:
                    received = receiver.receive_messages(max_wait_time=max_wait_time, max_message_count=max_messages)

                    for msg in received:
                        try:
                            # Extract and convert message body
                            body_data = msg.body

                            # Convert to string
                            if isinstance(body_data, bytes):
                                body_str = body_data.decode('utf-8')
                            elif isinstance(body_data, str):
                                body_str = body_data
                            else:
                                # Try to convert generator or other types
                                try:
                                    body_str = b''.join(body_data).decode('utf-8')
                                except:
                                    body_str = str(body_data)

                            # Parse JSON
                            body = json.loads(body_str)
                            messages.append({
                                'id': msg.message_id,
                                'body': body,
                                'message_obj': msg
                            })
                            logger.debug(f"Parsed message {msg.message_id}")

                        except json.JSONDecodeError as je:
                            logger.warning(f"Failed to parse JSON for message {msg.message_id}: {str(je)}")
                        except Exception as e:
                            logger.warning(f"Error processing message {msg.message_id}: {str(e)}")

            if messages:
                logger.info(f"Received {len(messages)} messages from queue '{queue_name}'")
            return messages

        except AzureError as e:
            logger.error(f"Azure Service Bus error receiving messages from {queue_name}: {str(e)}")
            return []
        except Exception as e:
            logger.error(f"Error receiving messages from Service Bus queue {queue_name}: {str(e)}")
            return []

    async def complete_message(self, message_id: str, message_obj=None) -> bool:
        """Mark message as processed (complete it in Service Bus)"""
        try:
            if not message_obj:
                logger.warning(f"Cannot complete message {message_id}: no message object provided")
                return False

            client = ServiceBusClient.from_connection_string(self.connection_string)
            with client:
                receiver = client.get_queue_receiver(queue_name=self.queue_name)
                with receiver:
                    receiver.complete_message(message_obj)
            logger.info(f"Message completed: {message_id}")
            return True

        except Exception as e:
            logger.error(f"Error completing message {message_id}: {str(e)}")
            return False

    async def dead_letter_message(
        self,
        message_id: str,
        reason: str,
        message_obj=None
    ) -> bool:
        """Move message to dead letter queue"""
        try:
            if not message_obj:
                logger.warning(f"Cannot dead letter message {message_id}: no message object provided")
                return False

            client = ServiceBusClient.from_connection_string(self.connection_string)
            with client:
                receiver = client.get_queue_receiver(queue_name=self.queue_name)
                with receiver:
                    receiver.dead_letter_message(message_obj, reason=reason)
            logger.warning(f"Message dead lettered: {message_id}, reason: {reason}")
            return True

        except Exception as e:
            logger.error(f"Error dead lettering message {message_id}: {str(e)}")
            return False
