"""
Responsible for:
- Listening to the queue.
- Receiving and decoding JSON messages.
- Calling our existing ingest_pdf() function.
- Sending ACK or NACK. (successful or unsuccessful)
- Using prefetch_count=1 to control task delivery.
"""

import json
from messaging.connection import get_connection
from ingestion.pipeline import ingest_pdf
from db.mongodb import update_document_status


def callback(channel, method, properties, body):
    document_id = None
    organization_id = None

    try:
        message = json.loads(body) # Convert JSON message into Python dictionary
        document_id = message["document_id"]
        organization_id = message["organization_id"]
        
        update_document_status( # Update status to processing
            document_id,
            "processing",
            organization_id,
            error=None
        )
        print("Processing document:", document_id)

        result = ingest_pdf(    #Execute existing ingestion pipeline
            pdf_path=message["pdf_path"],
            document_id=document_id,
            filename=message["filename"],
            organization_id=organization_id
        )

        if result["chunks"] == 0:
            raise ValueError("No chunks generated")

        update_document_status( #Update status to completed
            document_id,
            "completed",
            organization_id,
            chunks=result["chunks"],
            vectors=result["vectors"],
            error=None
        )
        print("Processing completed:", result)

    except Exception as e:
        print("Processing failed:", e)

        # Update status to failed
        if document_id:
            update_document_status(
                document_id,
                "failed",
                organization_id,
                error=str(e)
            )

        # Unsuccessful process
        channel.basic_nack(
            delivery_tag=method.delivery_tag,
            requeue=False
        )
    else:
        channel.basic_ack(   #Successful processing
            delivery_tag=method.delivery_tag
        )


def start_worker():
    connection = get_connection()
    try:
        channel = connection.channel()
        channel.queue_declare(
            queue="pdf_ingestion",
            durable=True
        )
        channel.basic_qos(prefetch_count=1) #only one unacknowledged message at a time
        channel.basic_consume(
            queue="pdf_ingestion",
            on_message_callback=callback, #callback function should handle incoming messages
            auto_ack=False
        )
        channel.start_consuming()

    except KeyboardInterrupt:
        print("Stopping worker...")

    finally:
        if connection.is_open:
            connection.close()


if __name__ == "__main__":
    start_worker()