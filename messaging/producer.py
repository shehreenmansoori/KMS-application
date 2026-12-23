"""
Responsible for publishing PDF ingestion tasks into the pdf_ingestion queue.

Instead of sending the entire PDF through RabbitMQ, 
we send a JSON message containing the information required to process it.
"""

import json
import pika #communicating with RabbitMQ
from messaging.connection import get_connection

def publish_task(pdf_path, document_id, filename,organization_id):
    connection = get_connection()
    try:
        channel = connection.channel()

        channel.queue_declare(
            queue="pdf_ingestion",
            durable=True #data isnt lost if broker restarts
        )

        message = {
            "pdf_path": str(pdf_path),
            "document_id": document_id,
            "filename": filename,
            "organization_id":organization_id
        }
        channel.confirm_delivery() #confirm that message is accepted

        channel.basic_publish(
            exchange="",
            routing_key="pdf_ingestion",
            body=json.dumps(message), #Converts Python dictionary to JSON
            mandatory=True,
            properties=pika.BasicProperties(
                delivery_mode=2,      #Persistant
                content_type="application/json"
            )
        )
        print("Task published:", document_id)

    finally: #close even if succeeds or fails
        connection.close()