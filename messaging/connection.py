"""
Responsible for establishing a connection between our 
Python application and RabbitMQ Cloud.
"""

import os
import pika #communicating with RabbitMQ
from dotenv import load_dotenv

load_dotenv()


def get_connection():
    url = os.getenv("RABBITMQ_URL")
    parameters = pika.URLParameters(url) #Convert the URL into connection parameters
    connection = pika.BlockingConnection(parameters) #Actual connection to MQ server
    return connection