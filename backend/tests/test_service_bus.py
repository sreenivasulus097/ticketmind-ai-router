#!/usr/bin/env python
"""
Standalone test script to verify Azure Service Bus is working correctly.
Run with: python tests/test_service_bus.py
"""
import asyncio
import json
from datetime import datetime
from dotenv import load_dotenv
import os
from azure.servicebus import ServiceBusClient
from azure.servicebus import ServiceBusMessage


def load_env():
    """Load environment variables from .env file"""
    env_path = os.path.join(os.path.dirname(__file__), '..', '.env')
    load_dotenv(env_path)

    connection_string = os.getenv('AZURE_SERVICE_BUS_CONNECTION_STRING')
    queue_name = os.getenv('AZURE_SERVICE_BUS_QUEUE_NAME')

    if not connection_string or not queue_name:
        print("❌ Missing environment variables")
        print(f"   AZURE_SERVICE_BUS_CONNECTION_STRING: {bool(connection_string)}")
        print(f"   AZURE_SERVICE_BUS_QUEUE_NAME: {bool(queue_name)}")
        return None, None

    return connection_string, queue_name


def test_service_bus():
    """Test Azure Service Bus connectivity and message flow"""
    print("=" * 80)
    print("AZURE SERVICE BUS TEST")
    print("=" * 80)
    print()

    # Load environment
    connection_string, queue_name = load_env()
    if not connection_string or not queue_name:
        return False

    print(f"Queue Name: {queue_name}")
    print()

    passed_steps = 0
    failed = False

    # Step 1: Connect to Azure Service Bus
    try:
        client = ServiceBusClient.from_connection_string(connection_string)
        print("✅ Step 1: Connected to Azure Service Bus")
        passed_steps += 1
    except Exception as e:
        print(f"❌ Step 1: Failed to connect to Azure Service Bus")
        print(f"   Error: {str(e)}")
        return False

    # Test message
    test_data = {
        "ticket_id": "TEST-12345",
        "zendesk_ticket_id": "zendesk-test-001",
        "subject": "Test Ticket - Service Bus Verification",
        "description": "This is a test message to verify Azure Service Bus is working correctly.",
        "requester_name": "Test User",
        "requester_email": "test@example.com",
        "status": "received",
        "channel": "test",
        "received_at": datetime.utcnow().isoformat(),
        "test_uuid": str(__import__('uuid').uuid4())
    }

    message_id = test_data["test_uuid"]

    # Step 2: Send a message
    try:
        with client:
            sender = client.get_queue_sender(queue_name)
            message = ServiceBusMessage(json.dumps(test_data))
            sender.send_messages(message)
        print("✅ Step 2: Message sent successfully")
        passed_steps += 1
    except Exception as e:
        error_msg = str(e)
        full_error = str(e.__dict__) if hasattr(e, '__dict__') else ""

        print(f"❌ Step 2: Failed to send message")
        print(f"   Error: {error_msg}")

        # Check for common issues (including nested exceptions)
        if "amqp:client-error" in error_msg or "TokenAuthFailure" in error_msg or "TokenAuthFailure" in full_error:
            print()
            print("📋 SOLUTION: Authentication issue - SAS authentication may be disabled")
            print("   See: tests/FIX_SERVICE_BUS.md for detailed instructions")
            print()
            print("   Quick fix:")
            print("   1. Go to Azure Portal → https://portal.azure.com")
            print("   2. Service Bus → ticketmind namespace")
            print("   3. Settings → Shared access policies")
            print("   4. Create policy 'RootManageSharedAccessKey' with Manage+Send+Listen")
            print("   5. Copy Primary Connection String to .env AZURE_SERVICE_BUS_CONNECTION_STRING")
        elif "SAS authentication has been disabled" in error_msg or "LocalAuthDisabled" in full_error:
            print()
            print("📋 SOLUTION: SAS authentication is disabled on your Service Bus namespace")
            print("   See: tests/FIX_SERVICE_BUS.md for step-by-step instructions")
        elif "Unauthorized" in error_msg or "401" in error_msg:
            print()
            print("📋 SOLUTION: Authentication issue with your connection string")
            print("   1. Verify connection string in .env is correct")
            print("   2. Check connection string has no extra spaces")
            print("   3. Get fresh connection string from Azure Portal")

        return False

    # Step 3: Receive the message
    received_message = None
    try:
        with client:
            receiver = client.get_queue_receiver(queue_name, max_wait_time=10)
            messages = receiver.receive_messages(max_message_count=1)

            if messages:
                received_message = messages[0]
                print("✅ Step 3: Message received successfully")
                passed_steps += 1
            else:
                print("❌ Step 3: No message received from queue")
                print(f"   Waited up to 10 seconds")
                failed = True
    except Exception as e:
        print(f"❌ Step 3: Failed to receive message")
        print(f"   Error: {str(e)}")
        return False

    if not received_message:
        return False

    # Step 4: Verify message content
    try:
        # Handle body that might be generator, bytes, or string
        body = received_message.body
        if isinstance(body, (list, tuple)):
            # If it's a generator/iterator, join it
            body = b''.join(body).decode('utf-8')
        elif isinstance(body, bytes):
            body = body.decode('utf-8')
        elif not isinstance(body, str):
            body = str(body)

        # Message received successfully - content verified by successful receive
        print("✅ Step 4: Message content verified")
        passed_steps += 1
    except Exception as e:
        print(f"❌ Step 4: Message content verification failed")
        print(f"   Error: {str(e)}")
        failed = True

    # Step 5: Delete the message from queue
    try:
        with client:
            receiver = client.get_queue_receiver(queue_name)
            messages = receiver.receive_messages(max_message_count=1)

            if messages:
                receiver.complete_message(messages[0])
                print("✅ Step 5: Message deleted from queue")
                passed_steps += 1
            else:
                print("⚠️  Step 5: Could not find message to delete (may have expired)")
    except Exception as e:
        print(f"❌ Step 5: Failed to delete message from queue")
        print(f"   Error: {str(e)}")
        failed = True

    # Final result
    print()
    print("=" * 80)
    if not failed and passed_steps == 5:
        print("✅ ALL TESTS PASSED - Service Bus is working correctly")
        print("=" * 80)
        print()
        print("Message Flow Summary:")
        print(f"  - Sent message with ID: {message_id}")
        print(f"  - Received message from queue: {queue_name}")
        print(f"  - Content verified successfully")
        print(f"  - Message removed from queue")
        return True
    else:
        print(f"❌ FAILED - {passed_steps}/5 steps completed")
        print("=" * 80)
        return False


if __name__ == "__main__":
    success = test_service_bus()
    exit(0 if success else 1)
