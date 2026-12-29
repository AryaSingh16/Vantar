# Fusion Bridge Datasets

This directory is intended for holding open-source datasets for realistic cross-domain fraud simulation.

## Included Adapters
The `adapters/` directory contains parsers for:
1. **CIC-IDS2017** (Cybersecurity Network Logs)
2. **PaySim** (Financial Mobile Money Transactions)

## Data Fusion Strategy (Synthetic Linkage)
Because these two datasets are from entirely different environments, there are no shared user identities or IP addresses natively. 
To facilitate the "Fusion" experiment, the financial adapter creates a **synthetic linkage layer** by mapping an IP address from the cyber dataset to an account in the financial dataset based on a deterministic seed. 

**Academic Disclaimer:** This linkage is synthetic and created purely for research and experimentation on correlation engines. It does not represent a single real-world attack.

## Instructions
1. Download the CIC-IDS2017 CSVs and place them in `datasets/cyber/`.
2. Download the PaySim CSV and place it in `datasets/financial/`.
3. Run `python -m scripts.ingest_real_data` to parse, link, and stream the combined events to the Kafka ingestion pipeline.
