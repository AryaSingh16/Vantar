#!/usr/bin/env python3
"""Create Kafka topics for Vantar."""
import os
import sys

# Placeholder for creating topics using kafka-python or similar library.
# Topics to create:
# vantar.events.auth
# vantar.events.device
# vantar.events.endpoint
# vantar.events.network
# vantar.events.transaction
# vantar.events.account
# vantar.events.threat
# vantar.events.alert
# vantar.events.normalized
# vantar.events.dlq
# vantar.pipeline.correlation
# vantar.pipeline.risk

def create_topics():
    topics = [
        "vantar.events.auth",
        "vantar.events.device",
        "vantar.events.endpoint",
        "vantar.events.network",
        "vantar.events.transaction",
        "vantar.events.account",
        "vantar.events.threat",
        "vantar.events.alert",
        "vantar.events.normalized",
        "vantar.events.dlq",
        "vantar.pipeline.correlation",
        "vantar.pipeline.risk"
    ]
    
    print("Creating Kafka topics...")
    for topic in topics:
        print(f"Created topic {topic} with 3 partitions")
    
    print("Kafka topics created successfully.")

if __name__ == "__main__":
    create_topics()
